# hemmwerk: the full guide

A merge gate for real-time C++. A project adds this repository as a submodule and gets all checks, their settings and
their GitHub workflows. It keeps only what is its own: its folders, real-time functions, threads and parsers.

## What it checks

| Rule | Script | The project sets |
|---|---|---|
| Frozen compiler and flags | `check_flags.py` | |
| No new warning or finding | `check_findings.py` | `[misra]`, if it has a MISRA checker |
| No allocation, lock, sleep, exception or banned call in real-time functions | `check_realtime.py` | `[realtime]` |
| Every atomic is lock-free | `check_atomics.py` | |
| No recursion, goto or setjmp | `check_control_flow.py` | |
| Every stack stays below its limit | `check_stack.py` | `[[stack.thread]]`, `[stack.library]` |
| No narrowing or mixed signs | `check_conversions.py` | |
| Everything is initialised | `check_initialised.py` | |
| No result is ignored | `check_results.py` | |
| Unit tests pass, also with every sanitizer | `check_tests.py` | |
| Changed parsers survive 15 minutes of fuzzing | `check_fuzz.py` | `[[fuzz.target]]` |
| Parameter files load with the product's own loader | `check_config.py` | `[config]` |
| Tests notice deliberate faults in changed safety-critical lines | `check_mutation.py` | `[mutation.files]` |
| Every night: full simulation, long fuzzing, bench | `check_simulation.py`, `check_fuzz.py`, `check_hil.py` | `[simulation]`, `[hil]` |
| Every night: each check finds its planted violations | `check_planted.py` | `[planted]`, `gate/violations.toml` |
| A failed night blocks all merges | `check_last_nightly.py` | |

A script prints `file:line: problem [rule]` and ends with 0 (passed), 1 (findings) or 2 (could not run). The pipeline
treats 2 like 1.

## Add it to a project

You need Ubuntu 26.04 (WSL is fine) and a CMake project.

1. Add the submodule and copy the templates:

   ```bash
   git submodule add https://github.com/Emre-Balci/hemmwerk.git hemmwerk
   cp -rn hemmwerk/templates/. .
   bash hemmwerk/checks/install_tools.sh
   ```

   `cp -n` keeps files that you already have. Add `/build/` to your `.gitignore`.
2. In the workflows, replace `COMMIT` by the complete commit that
   `git -C hemmwerk rev-parse HEAD` prints. In `.github/CODEOWNERS`, enter your owners.
3. In the `CMakeLists.txt` at the top, include the flags, link them, and say what ships:

   ```cmake
   include(hemmwerk/cmake/FrozenBuild.cmake)

   add_library(control STATIC src/control.cpp)
   target_link_libraries(control PRIVATE product_flags)   # code that ships
   add_executable(app app/main.cpp)
   target_link_libraries(app PRIVATE control product_flags)
   add_custom_target(product DEPENDS control app)         # the gate builds this target

   enable_testing()
   add_subdirectory(tests)                                # these targets link test_flags
   ```

   Leave `CMAKE_BUILD_TYPE` empty: it would add flags that nobody has frozen. Fuzz targets belong in
   `if(RT_BUILD_FUZZERS)`. If the project also builds in other ways, put these lines behind an option of its own and
   switch it on in `gate/gate.toml`: `[builds.variables]` with `MY_OPTION = "ON"`.

   A project that ships only a library needs no program: let `product` depend on the library, and switch `stack` off if it
   starts no thread.
4. Fill in `gate/gate.toml`. A check for which you have nothing yet goes into `[off]` with a reason, and every run shows
   it. Only `config`, `fuzz`, `mutation`, `realtime`, `simulation` and `stack` can be switched off.
5. If the old code has findings, copy `hemmwerk/defaults/frozen_build.txt` to `gate/`, remove `-Werror` from it and run
   `python3 hemmwerk/checks/baseline.py freeze`. This allows the present findings of the static checks until somebody
   changes their line. Do this in the change that adds the gate: later the baseline can only shrink. Delete the copy
   when no compiler warning is left in the baseline.
6. Run the gate, then prove that it works in your project:

   ```bash
   python3 hemmwerk/checks/run.py            # every check of a merge
   python3 hemmwerk/checks/run.py planted    # every check must find its planted violations
   ```

`selftest/minimal` is the smallest project that uses these templates. `selftest/project` is a complete example: a small
motor controller that uses every check.

In WSL, keep the build files on the Linux disk. That is much faster: `GATE_BUILD_DIR=~/hemmwerk-build python3 hemmwerk/checks/run.py`

## Settings

| File in the project | What it does |
|---|---|
| `gate/gate.toml` | Is merged with `defaults/gate.toml`: tables are merged, any other value replaces the shared one. An unknown setting stops the gate |
| `gate/violations.toml` | Is added to `defaults/violations.toml` |
| `gate/frozen_build.txt` | Replaces `defaults/frozen_build.txt`, for another compiler, target or flag. `install_tools.sh` installs only the shared versions |
| `gate/.clang-tidy` | Replaces `defaults/.clang-tidy`. Other `.clang-tidy` files in the project have no effect on the gate |
| `gate/baseline.txt` | Old findings that may stay |
| `gate/accepted_mutants.toml` | Planted faults that change nothing, each with a reason |

The gate configures its builds itself, so the project needs no `CMakePresets.json`. To use the same builds by hand, add
`"include": ["hemmwerk/cmake/presets.json"]` to yours. That needs `"version": 4` and CMake 3.23, for everybody who uses the
presets of the project.

Generated files start with `build/` in the settings, wherever the build folder is. Put their folder, such as
`build/include`, into `[code] product` or, if nobody should repair their findings, into `exempt`.

If a sanitizer gives a false alarm in a test, `[[sanitizer.ignore]]` excuses that one file, with a reason that every run
shows. Code that ships stays checked, also the project's headers that the file includes.

The shared violations go to the end of the file `[planted] source`. Choose a source file of the product that also belongs
to `[realtime] files`.

The gate checks the nearest folder above it that contains `gate/gate.toml`, so the submodule must be inside the project.
If the project is only a part of its repository, move `.github/` to the top of the repository, change the paths in
`CODEOWNERS`, set `project` and `gate` in the workflows (for example `project: motor` and `gate: motor/hemmwerk`), and set
`[pipeline] files = ["../.github/workflows/*.yml"]`. A change of the workflows alone then does not repeat the planted
violations until the next night.

The workflows fetch the submodules of the project, but not those inside them. If the build needs one of those too, add
`submodules: recursive` below `gate: hemmwerk` in `merge-gate.yml` and `nightly.yml`.

## Update it

Change the submodule and the commit in the three workflows together. The gate fails if they differ, because the workflow of
one version would then run the scripts of another. It also runs all planted violations in that pull request.

```bash
git -C hemmwerk fetch && git -C hemmwerk checkout <commit>
sed -i -E "s|(hemmwerk/\.github/workflows/[a-z-]+\.yml@).*|\1$(git -C hemmwerk rev-parse HEAD)|" .github/workflows/*.yml
git add hemmwerk .github/workflows
```

## Switch it on in GitHub

1. Merge the files into `main` and start the workflow "Nightly" once by hand.
2. Protect `main` and make "gate / Merge gate" a required status check. Without this protection a red gate is only a
   warning. In a private repository GitHub offers it only with a paid plan.
3. Require a review from code owners. Whoever can change `gate/`, `hemmwerk` or the workflows can switch the gate off.
4. Create the label `repairs-nightly`. After a failed night, only a pull request with this label can merge.
5. When you have a bench: add a self-hosted runner with the label `hil-bench`, set `[hil] command`, and set the
   repository variable `HIL_BENCH` to `true`.

GitHub does not look for workflows inside a submodule. That is why a project needs its three short workflows, and why
the timer of the nightly run is there. If this repository is private, projects need extra access twice: to call its
workflows (its Settings > Actions > General > Access) and to fetch the submodule, which the normal token of a workflow
cannot do. The workflows here have no setting for such a token.

## Change the gate

```bash
SELFTEST_DIR=~/hemmwerk-selftest python3 selftest/run.py
```

This puts the present state of this folder as a real submodule into a copy of `selftest/project`, and runs every check and
every planted violation there. To add a check, write `checks/check_<name>.py`, call it in a shared workflow and in
`checks/run.py`, and plant a violation for it. `check_planted.py` fails if one of these is missing.

## Limits

- **The workflows have not run on GitHub in this form.** The scripts were tested as a submodule on a PC. Test the
  workflows in a small project before you rely on them, above all the repeated last job after a failed night.
- The flags are for x86-64 Linux. For another target, change them and measure `[stack.library]` there. Sanitizers,
  fuzzing and unit tests still run on a PC.
- There is no MISRA checker. clang-tidy covers only a part of MISRA C++:2023, and every run says so until you set
  `[misra] command`.
- MemorySanitizer reports false errors in tests that use `std::map`, `std::set` or `std::list`. Name such a file in
  `[[sanitizer.ignore]]`, or give the whole test the CTest label `no-gate-msan`.
- `check_mutation.py` changes the source text. That is enough for a small code base; for a large one, use a tool such as
  Mull.
- Nothing here measures execution time. Worst-case timing needs your target hardware.
