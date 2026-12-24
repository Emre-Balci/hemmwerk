"""The call graph of the product, from the .ci files that GCC writes with -fcallgraph-info=su."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field

import lib

_NODE = re.compile(r'^node: \{ title: "(?P<key>[^"]+)" label: "(?P<label>(?:[^"\\]|\\.)*)"', re.MULTILINE)
_EDGE = re.compile(r'^edge: \{ sourcename: "([^"]+)" targetname: "([^"]+)"(?: label: "([^"]*)")?', re.MULTILINE)
INDIRECT = "__indirect_call"


@dataclass
class Function:
    key: str
    name: str = ""  # qualified name without parameters
    path: str = ""
    line: int = 0
    stack: int | None = None  # None: not compiled here, so a library function
    dynamic: bool = False  # the frame has no fixed size
    calls: list[tuple[str, str, int]] = field(default_factory=list)  # key, path and line of the call

    @property
    def symbol(self) -> str:
        """The name for the linker. GCC puts the file name in front of functions that several files may define."""
        return self.key.rpartition(":")[2]


def _closing(text: str, position: int) -> int:
    depth = 0
    for at in range(position, len(text)):
        depth += (text[at] == "(") - (text[at] == ")")
        if depth == 0:
            return at
    return len(text)


def qualified(signature: str) -> str:
    """rt::Queue<int, 4ul>::push from "bool rt::Queue<int, 4ul>::push(int const&)". Unnamed namespaces are left out."""
    signature = signature.replace("(anonymous namespace)::", "")
    position = depth = start = 0
    while position < len(signature):
        letter = signature[position]
        if depth == 0:
            if letter == " ":
                start = position + 1
            elif re.match(r"operator\b", signature[position:]) and signature[:position].endswith(("::", " ", "")):
                word = "operator()" if signature.startswith("operator()", position) else "operator"
                end = signature.find("(", position + len(word))
                return signature[start:end] if end >= 0 else signature[start:]
            elif letter == "(":
                end = _closing(signature, position)
                if not signature.startswith("::", end + 1):  # "f()::Local" is a class inside of a function
                    return signature[start:position]
                position = end
        depth += (letter in "<{") - (letter in ">}")
        position += 1
    return signature[start:]


def _place(text: str) -> tuple[str, int]:
    match = re.fullmatch(r"(.+?):(\d+):\d+", text)
    return (lib.relative(match[1]), int(match[2])) if match else ("", 0)


def _resolve_aliases(functions: dict[str, Function]) -> None:
    """Replaces names without a size that stand for a function that has one.

    GCC writes the constructors that are called as aliases of the ones it compiles. It also leaves out the file name
    when a function calls a template or inline function that only another file has compiled.
    """
    compiled = defaultdict(list)
    for function in functions.values():
        if function.stack is not None:
            compiled[function.symbol].append(function)
    real: dict[str, str] = {}
    for key, function in functions.items():
        if function.stack is None and function.calls:
            real[key] = function.calls[0][0]
        elif function.stack is None and compiled[key]:
            real[key] = max(compiled[key], key=lambda candidate: candidate.stack or 0).key

    def follow(key: str) -> str:
        while key in real:
            key = real[key]
        return key

    for function in functions.values():
        function.calls = [(follow(key), path, line) for key, path, line in function.calls]
    for key in real:
        del functions[key]


def load(built: lib.Build) -> dict[str, Function]:
    files = sorted(built.folder.rglob("*.ci"))
    if not files:
        lib.cannot_run("the product build wrote no call graph (-fcallgraph-info=su)")
    functions: dict[str, Function] = {}
    for file in files:
        text = file.read_text(encoding="utf-8", errors="replace")
        for match in _NODE.finditer(text):
            function = functions.setdefault(match["key"], Function(match["key"]))
            label = match["label"].split("\\n")
            size = next((found for part in label if (found := re.fullmatch(r"(\d+) bytes \((.*)\)", part))), None)
            if size is not None:  # otherwise a declaration: the definition is in another file or in a library
                function.path, function.line = _place(label[1])
                function.stack, function.dynamic = int(size[1]), size[2] == "dynamic"
        for source, target, place in _EDGE.findall(text):
            functions[source].calls.append((target, *_place(place)))
    _resolve_aliases(functions)
    symbols = "\n".join(function.symbol.partition(".")[0] for function in functions.values())  # f.part.0 is a part of f
    names = lib.run(["c++filt"], input=symbols).stdout.splitlines()
    for function, name in zip(functions.values(), names, strict=True):
        # With -D_FORTIFY_SOURCE the compiler calls __printf_chk instead of printf.
        function.name = re.sub(r"^__(\w+)_chk$", r"\1", qualified(name))
    return functions


def named(functions: dict[str, Function], name: str) -> list[Function]:
    """The compiled functions with this qualified name, without the parts that GCC has split off."""
    return [f for f in functions.values() if f.name == name and f.stack is not None and "." not in f.symbol]


def find(functions: dict[str, Function], name: str) -> Function:
    """The compiled function with this qualified name. The gate must not pass because of a typing error."""
    found = named(functions, name)
    if len(found) != 1:
        lib.cannot_run(f"gate/gate.toml names {name}, but the call graph has {len(found)} functions of that name")
    return found[0]


def targets(functions: dict[str, Function], caller: Function) -> list[tuple[Function, str, int]]:
    """What a function calls. Calls through a pointer lead to the functions listed in [stack.indirect]."""
    listed = lib.SETTINGS["stack"].get("indirect", {}).get(caller.name)
    result = []
    for key, path, line in caller.calls:
        if key == INDIRECT and listed is not None:
            result += [(find(functions, name), path, line) for name in listed]
        else:
            result.append((functions[key], path, line))
    return result


def reachable(functions: dict[str, Function], start: Function) -> dict[str, list[tuple[Function, str, int]]]:
    """Every function that start can reach, each with a call chain that leads to it."""
    chains: dict[str, list[tuple[Function, str, int]]] = {start.key: []}
    queue = [start]
    while queue:
        caller = queue.pop(0)
        for target, path, line in targets(functions, caller):
            if target.key not in chains:
                chains[target.key] = [*chains[caller.key], (target, path, line)]
                queue.append(target)
    return chains


def cycles(functions: dict[str, Function]) -> list[list[Function]]:
    """Every group of functions that can call themselves again (Tarjan's algorithm, without recursion)."""
    order: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    found = []
    for root in functions:
        if root in order:
            continue
        work = [(root, iter(targets(functions, functions[root])))]
        order[root] = low[root] = len(order)
        stack.append(root)
        on_stack.add(root)
        while work:
            key, pending = work[-1]
            for target, _, _ in pending:
                if target.key not in order:
                    order[target.key] = low[target.key] = len(order)
                    stack.append(target.key)
                    on_stack.add(target.key)
                    work.append((target.key, iter(targets(functions, target))))
                    break
                if target.key in on_stack:
                    low[key] = min(low[key], order[target.key])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[key])
                if low[key] == order[key]:
                    group = []
                    while not group or group[-1] != key:
                        group.append(stack.pop())
                        on_stack.discard(group[-1])
                    calls_itself = any(target.key == key for target, _, _ in targets(functions, functions[key]))
                    if len(group) > 1 or calls_itself:
                        found.append([functions[member] for member in reversed(group)])
    return found
