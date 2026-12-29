# hemmwerk

```text
██╗  ██╗███████╗███╗   ███╗███╗   ███╗██╗    ██╗███████╗██████╗ ██╗  ██╗
██║  ██║██╔════╝████╗ ████║████╗ ████║██║    ██║██╔════╝██╔══██╗██║ ██╔╝
███████║█████╗  ██╔████╔██║██╔████╔██║██║ █╗ ██║█████╗  ██████╔╝█████╔╝
██╔══██║██╔══╝  ██║╚██╔╝██║██║╚██╔╝██║██║███╗██║██╔══╝  ██╔══██╗██╔═██╗
██║  ██║███████╗██║ ╚═╝ ██║██║ ╚═╝ ██║╚███╔███╔╝███████╗██║  ██║██║  ██╗
╚═╝  ╚═╝╚══════╝╚═╝     ╚═╝╚═╝     ╚═╝ ╚══╝╚══╝ ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝

      push ─────── click ─────── hold ─────── click ─────── merge
```

**The bouncer for real-time C++.** Hemmwerk is a merge gate: a set of strict checks that a project adds as a
submodule and runs in its CI. Code that waits, allocates, overflows or bluffs does not get in.

*(Hemmwerk: German for the escapement, the part of a clock that holds the wheels back and lets them through one tooth at a
time. This one does it with pull requests.)*

<p align="center">
  <img src="docs/escapement.svg" width="460" alt="A swinging pendulum rocks a blue anchor, which lets a brass wheel through one tooth at a time">
</p>

```text
    Not on the list tonight:

        malloc in the control loop .... "just a small one"
        a mutex ....................... "it's never contended"
        recursion ..................... "it always ends"
        -ffast-math ................... "close enough"
        a warning ..................... "it was already there"
```

## Who works the door

```text
                       .-----------------------------.
    pull request ===>  |  static checks              |
                       |  tests x 6 (4 sanitizers)   |  ===>  main
                       |  fuzzing, planted faults    |
                       '-----------------------------'
                          one "no" and you stay out
```

| The bouncer | What it catches |
|---|---|
| **Real-time** | Allocations, locks, sleeps, exceptions and other unbounded calls, followed through the whole call graph |
| **Stack and flow** | Stacks over their limit, recursion, `goto`, atomics with a hidden lock |
| **Correctness** | New warnings, narrowing, uninitialised values, ignored results, flags that are not the frozen ones |
| **Tests** | Unit tests in GCC and Clang builds and under ASan with UBSan, TSan, MSan and RTSan |
| **Troublemakers** | Fuzzes changed parsers, and breaks your safety-critical lines on purpose to see if a test notices |
| **Night shift** | Long fuzzing, full simulation, and a drill: every check must catch faults planted for it |

And who checks the bouncer? He does. If a check misses its planted fault, the night fails, and nothing merges until it is
repaired.

## Hire it

```bash
git submodule add https://github.com/Emre-Balci/hemmwerk.git
cp -rn hemmwerk/templates/. .              # settings and three short workflows
bash hemmwerk/checks/install_tools.sh      # GCC 15, Clang 21, CMake, Ninja
```

Name your folders, real-time functions and threads in `gate/gate.toml`, link the frozen flags in CMake
([the guide](docs/GUIDE.md#add-it-to-a-project) shows the few lines), and open the door:

```bash
python3 hemmwerk/checks/run.py
```

No parser yet? No simulation? Switch that check off, with a reason. Every run will read the reason out loud.

It works the door on Ubuntu 26.04 (WSL is fine), for x86-64 Linux targets.

## Look behind the door

- **[The full guide](docs/GUIDE.md)**: setup, every setting, updates, GitHub, limits
- **[The coding rules](docs/CODING_RULES.md)**: real-time C++ rules for control software, each with a priority and a reason
- **[The smallest project](selftest/minimal)** and **[one that uses everything](selftest/project)**
- **[taktwerk](https://github.com/Emre-Balci/taktwerk)**: the sibling. It keeps the beat, hemmwerk decides who gets in

```text
     _____
    /     \     A green gate is not a safety case. It does not measure
   | () () |    execution time, and it is no MISRA checker. The shared
    \  ^  /     workflows are new: try them on a small project first.
     |||||
```

[MIT](LICENSE). Mind the pendulum.
