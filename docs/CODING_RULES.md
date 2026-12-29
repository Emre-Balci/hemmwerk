# Real-Time C++ Coding Rules for Control Software

Dec 22, 2026 · Emre BALCI

## How to use this guide

Nobody has to learn 318 rules. Learn the [ten core rules](#the-ten-core-rules), let CI check what a tool can check, and look up the rest when your work touches that subject.

- **You write code:** know the ten core rules, then read the Must and Should rows of the chapter you need, plus the If used rows that your project profile lists.
- **You review code:** ask the questions in [chapter 10](#10-checklists-for-merge-review-and-release). A tool checks the rest.
- **You lead a project:** fill in the project profile below, then follow [Running it](#running-it).

Every rule has one of four priorities:

| Priority | Rules | What it means | How to depart from it |
| --- | --- | --- | --- |
| Must | 65 | Breaking it can cause a missed deadline, an undefined state or an unsafe output, or leaves a release without proof. | With a written deviation that someone outside the project approves. For one of the ten core rules, the head of the department and the safety manager must both sign. |
| Should | 131 | The normal way of working. | With one line in the merge request that gives the reason. |
| Optional | 46 | Useful in some projects. It costs effort, so leave it out until a measurement or a real problem calls for it. | Nothing to write. |
| If used | 76 | Applies only if the product contains that technology, and then counts as a Must. | As for a Must. |

### Find your chapter

| Chapter | Read it when you |
| --- | --- |
| [1. Core principles](#1-core-principles) | plan a project or set time budgets |
| [2. Memory management](#2-memory-management) | reserve, size or free memory |
| [3. Data layout and caches](#3-data-layout-and-caches) | choose containers or arrange data for speed |
| [4. Concurrency and multicore](#4-concurrency-and-multicore) | share data between tasks, interrupts or cores |
| [5. Timing and measurement](#5-timing-and-measurement) | write time-critical code or measure it |
| [6. Language features](#6-language-features) | write C++ of any kind |
| [7. Numerics](#7-numerics) | calculate with floats, fixed point or integers |
| [8. Compiler and build](#8-compiler-and-build) | set up or change the build |
| [9. Tooling](#9-tooling) | choose, update or qualify tools |
| [10. Checklists](#10-checklists-for-merge-review-and-release) | merge, review or release |
| [11. Safety standards](#11-safety-standard-cross-reference) | prepare for an assessment |
| [12. OS setup, real-time-safe APIs and data exchange](#12-os-setup-real-time-safe-apis-and-data-exchange) | set up Linux, write interrupt handlers, call library functions or pass data between threads |
| [13. Architecture and design patterns](#13-architecture-and-design-patterns) | design components, schedules, state machines or error handling |
| [14. Robustness and verification](#14-robustness-rules-and-verification) | plan tests, coverage or proof of timing |
| [15. Lessons from open-source codebases](#15-lessons-from-open-source-flight-rtos-and-automotive-codebases) | want to see how PX4, NASA cFS, Zephyr or AUTOSAR solve a problem |
| [16. Control loops, modes and data integrity](#16-control-loops-modes-and-data-integrity) | read sensors, write a controller, change modes or store data |

### Project profile

Go through this table once at the start of a project and note which rows apply. Their rules then count as Must for the whole project, and you can ignore the other If used rules.

| If the product has | These rules become Must |
| --- | --- |
| Linux | M-07, M-08, OS-01 to OS-07, OS-09, V-03, V-04; with dynamic linking also B-16 |
| FreeRTOS | RO-05; with its memory protection also RO-08 |
| Xenomai or another dual kernel | RO-22 |
| seL4 | RO-30, RO-31 |
| Interrupt handlers in your own code, as on most microcontrollers | MC-01, MC-02; with DMA and a data cache also MC-03 |
| More than one active core | AU-16 to AU-18; with hyper-threading also C-13; on hybrid CPUs also C-15 |
| Software of different criticality on one computer | AR-06 |
| Locks, semaphores, lock-free exchange or shared memory | C-11, C-17, S-32, X-01, X-04, X-05 |
| Safety-relevant messages between controllers | AU-09, AU-10, MO-09 |
| ROS 2, DDS or iceoryx | RO-12 to RO-16, RO-20, AU-07, AU-15 |
| EtherCAT or a similar fieldbus | RO-23 to RO-25 |
| Redundant sensors or channels | IN-08, AU-21, MO-10 |
| Clocks synchronised by PTP, gPTP or GNSS | TM-02 |
| Logical Execution Time | AU-02, AU-03 |
| AUTOSAR Adaptive | AU-04, AU-06, AU-07 |
| Driver assistance, or a planner that commands the actuators | AU-23, AU-24 |
| A GPU | M-15, T-08, N-12 |
| An x86 processor | B-03 |
| Link-time optimisation, or SIMD code chosen at run time | B-05, B-12 |
| Polymorphic allocators (std::pmr), hash tables or work queues | M-04, D-04, FS-14 |
| Configuration tables or command sequences loaded in service | FS-18, FS-19 |
| Operator or remote commands that can cause a hazard | MO-08 |
| Memory with error correction (ECC) | DI-01 |
| Data saved to flash or EEPROM | DI-04 |
| Cryptography | L-15 |
| Over-the-air updates | TO-12 |
| Code generated from a model | V-21 |
| Code written with an AI assistant | TO-13 |
| DO-178C Level A | V-08 |

## The ten core rules

These ten rules apply to every project. The sentence under Core rule is the rule itself; the Must rules under Details follow the normal waiver process. Only the head of the department and the safety manager together can waive a core rule, in writing and with an expiry date. In existing code, old violations go on a dated list that may only shrink.

| # | Core rule | Why | Checked by | Details |
| --- | --- | --- | --- | --- |
| 1 | **Give every real-time task a time budget in numbers. Detect and count every overrun, and define what happens after one.** | In control, a late result is a wrong result. On Mars Pathfinder, one task that finished too late [reset the spacecraft](https://www.cs.unc.edu/~anderson/teach/comp790/papers/mars_pathfinder_long_version.html) several times. | Timing tests on the target; an overrun counter in the telemetry | P-01, LP-03, AR-09 |
| 2 | **Allocate and free no memory in a real-time task after start-up, in your own code or in libraries.** | The Spirit rover’s project enforced this for its own code only. A bought-in file system then [filled the heap](https://www.cs.princeton.edu/courses/archive/spr08/cos333/mars.rover.pdf) and sent the rover into a loop of resets. | A trapping allocator in test builds; RealtimeSanitizer | M-01, M-02, M-12, TO-09 |
| 3 | **Never wait without a time limit, and give every shared variable one owner.** | A lock held by a low-priority task caused the Pathfinder resets. In 2026, a higher-priority message interrupted an update in the UK’s flight-data system, and [more than 2,000 flights](https://www.nats.aero/wp-content/uploads/2026/09/NATS-Preliminary-Investigation-Report-into-NAS-Incident-on-08-Sept-2026-Issued-16-Sept-2026.pdf) were disrupted (preliminary report). | Clang’s nonblocking analysis; RealtimeSanitizer; ThreadSanitizer | C-01, C-03, S-31 |
| 4 | **Use no recursion, give every loop except a task’s main loop a provable upper limit, and prove the stack size of every task.** | Without these limits nobody can bound a task’s worst-case time or memory. No recursion and bounded loops are also the first two rules of the [Power of 10](https://spinroot.com/gerard/pdf/P10.pdf). | clang-tidy; GCC’s -Wstack-usage=; WCET analysis | S-01, S-02, M-10 |
| 5 | **Check every narrowing conversion, overflow and division, and every counter that can wrap.** | An unchecked conversion [destroyed the first Ariane 5](https://www.di.unito.it/~damiani/ariane5rep.html). A counter overflow could [cut all AC power on a Boeing 787](https://www.govinfo.gov/content/pkg/FR-2018-10-16/html/2018-22152.htm). A division by zero could [switch off the power steering](https://static.nhtsa.gov/odi/rcl/2026/RCLRPT-26V721-7592.pdf) in 635,808 Honda and Acura cars. | Compiler warnings, clang-tidy and UBSan; divisions also in review | L-08, N-05, N-07, N-08, TM-01 |
| 6 | **Initialise everything, and leave no undefined behaviour in the code.** | CrowdStrike’s 2024 outage came from [one read past the end of an array](https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf). A compiler may turn undefined behaviour into anything. | Warnings as errors; ASan, UBSan and TSan; MemorySanitizer or Valgrind for uninitialised reads; the hardened library | S-27, S-09, B-08 |
| 7 | **Ignore no error. Choose the reaction to a fault for each function, give it a time limit, and test it by injecting the fault.** | In 13 of the 36 incidents in the next section, the reaction was itself the hazard: a shutdown, a reset or a false alarm. | The nodiscard attribute; fault-injection tests | S-11, S-16, MO-03, MO-11, V-12, AR-19 |
| 8 | **Check every input before use, and send every actuator command through one last limiting stage.** | ESA’s Schiaparelli lander [accepted a negative altitude](https://sci.esa.int/documents/33431/35950/1567260317467-ESA_ExoMars_2016_Schiaparelli_Anomaly_Inquiry.pdf) and shut its engines down 3.7 km above Mars. On Qantas flight 72, false data from one unit [caused two nose-down commands](https://www.aussieairliners.org/a330/vh-qpa/QF72%20Incident%20Report%20A330%20VH-QPA%20ao2008070.pdf), and at least 119 people were hurt. | Fault-injection and limit tests | IN-01, IN-06, CL-05 |
| 9 | **Ship exactly the build you tested: one frozen compiler, one set of flags, hardening checks on.** | A different compiler or flag can change results and timing, so a test of another build proves little. At Google the hardening checks [found over 1,000 bugs](https://security.googleblog.com/2024/11/retrofitting-spatial-safety-to-hundreds.html?m=1) at an average cost of 0.3%. | CI compares compiler and flags; board tests read the firmware hash first (V-15) | B-01, B-02, B-08 |
| 10 | **Merge no new finding, and verify every change again on every product variant it can affect, parameter files included.** | Changes that nobody verified again played a part in 14 of the 36 incidents. Wrong parameters, uploaded without the planned check, helped destroy [Japan’s Hitomi satellite](https://www.jaxa.jp/press/2016/06/files/20160614_hitomi_01_j.pdf). | The merge gate in CI; the release checklist | V-07, V-17, V-20, FS-26 |

Why only ten? Long rule lists change little in what developers do, while a short list works if people can remember it and tools can check it. That is the argument of Gerard Holzmann, who wrote the [Power of 10](https://spinroot.com/gerard/pdf/P10.pdf) at JPL. Two studies of NXP software point the same way: only [9 of 72](https://repository.tudelft.nl/file/File_b2b8419b-0056-495e-92e6-267858ecffe5) and [10 of 88](https://repository.tudelft.nl/file/File_40e3704d-b085-48d9-907a-5b6e1c38c3bf?preview=1) MISRA C rules pointed to faulty lines better than chance.

## What has failed in fielded software

Most of the failures were not coding slips. We read public reports on 36 incidents in space, aviation, road vehicles, rail, air traffic control, medicine and IT. A coding rule would have caught the direct cause in 13 of them. The other 23 came mainly from the reaction to a fault, from changes that nobody verified again, and from sensors that were trusted or rejected wrongly. Chapter 16 and the verification rules V-14 to V-20 answer these, which is why so many of them are a Must.

| What went wrong | Incidents | Example | Rules that answer it |
| --- | --- | --- | --- |
| Tests missed the real operating conditions | 17 | [Boeing Starliner, 2019](https://oiir.hq.nasa.gov/asap/documents/ASAP_Public_Meeting_Minutes_May_26_2020_Signed_TAGGED.pdf): a coding error in the mission timer got past every test and cut the flight short | V-11, V-19, FS-26 |
| A change or a reused part was not verified again | 14 | [Volvo, 2025](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V392-9331.pdf): after a faulty change, some cars could lose their brakes on a long downhill coast | V-17 |
| The reaction to a fault was the hazard | 13 | [Ford, 2025](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V488-4203.pdf): a normal voltage dip could trip a monitor, and brake assist then stayed off for the rest of the drive | MO-03, MO-04, IN-05, S-16 |
| A sensor or an estimate was wrongly trusted or rejected | 11 | [ispace, 2023](https://www.ispace-inc.com/2023/05/26/ispace-announces-results-of-the-hakuto-r-mission-1-lunar-landing/): the lander rejected a correct altitude reading at a crater rim, hovered 5 km up and ran out of fuel | IN-01 to IN-07 |
| Warnings were not followed up, or evidence was lost | 11 | [Cambrian Coast railway, 2017](https://assets.publishing.service.gov.uk/media/5df8fa1be5274a08de86827d/R172019_191219_Cambrian_Coast_line.pdf): the control system restarted itself 10 to 12 times a year, until one restart lost the temporary speed limits | V-18, MO-05 |
| Redundant channels or monitors failed together | 8 | [UK air traffic control, 2023](https://caa.co.uk/publication/download/20648): one flight plan stopped the main system and its backup within 20 seconds | MO-10, IN-07, AU-22 |
| A number, time or counter error | 6 | [Boeing 787](https://www.govinfo.gov/content/pkg/FR-2018-10-16/html/2018-22152.htm): a counter in the generator controls overflows after 248 days of power | L-08, N-05, N-07, N-08, TM-01, TM-03 |
| State was lost, latched or added up over a restart or mode change | 6 | [Mars Polar Lander, 1999](https://ntrs.nasa.gov/api/citations/20000061966/downloads/20000061966.pdf): a short signal while the legs unfolded was stored as touchdown and probably shut the engines down early | MO-02, MO-05 |
| Parameters were not tested like code | 5 | [CrowdStrike, 2024](https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf): a content file asked for an input that did not exist | V-20, FS-17, FS-18 |
| A race or a priority error | 4 | [UK flight-data system, 2026](https://www.nats.aero/wp-content/uploads/2026/09/NATS-Preliminary-Investigation-Report-into-NAS-Incident-on-08-Sept-2026-Issued-16-Sept-2026.pdf): a higher-priority message interrupted an update at the wrong millisecond | C-01, C-03, AR-10 |
| A release went to everyone at once, or a fix came too late | 4 | [Jeep Wrangler 4xe, 2025](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V710-7238.pdf): after an over-the-air update, 24,238 cars could lose drive while moving | TO-12, MO-09 |
| Two sides of an interface disagreed | 3 | [Mars Climate Orbiter, 1999](https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf): a ground file used English units instead of metric ones | FS-01, AR-20, AR-21, TO-09 |
| Nothing limited a function’s authority | 2 | [Boeing 737 MAX, 2018 and 2019](https://www.govinfo.gov/content/pkg/FR-2020-11-20/html/2020-25844.htm): one false sensor could command nose-down trim again and again | IN-06, CL-05, AU-23, AU-24 |
| Memory ran out | 1 | [Spirit rover, 2004](https://www.cs.princeton.edu/courses/archive/spr08/cos333/mars.rover.pdf): a bought-in file system filled the heap | M-01, M-02, M-12, TO-09 |
| Memory was corrupted from outside | 1 | [Airbus A320, 2025](https://www.airbus.com/en/newsroom/press-releases/2025-11-airbus-update-on-a320-family-precautionary-fleet-action): solar radiation may have corrupted flight-control data | DI-01 to DI-03 |

We sorted the incidents ourselves, and one incident can count in several rows. The sample holds only cases with public reports, so the numbers show what recurs, not how often it happens. The A320 and the 2026 UK cases are still under investigation, and the Mars Polar Lander cause is the review board’s most probable one. Toyota’s throttle case is not counted, because the sources disagree about its cause.

## Running it

This section turns the rules into daily work with as little paperwork as possible. Where a number comes from a source, the source is linked. The others are starting points, so adjust them to your department.

### Roll out in four phases

| Phase | What to do | Gate: must be met before the next phase starts |
| --- | --- | --- |
| 1. Prepare | Freeze compiler, flags and tool versions. Record old findings. | Two clean builds give the same binary |
| 2. Core rules | Put a check in CI or a test behind each of the ten core rules. | Every planted violation blocks the merge |
| 3. All Musts | Give every Must a tool check, a test or a review question. | No Must without a check, all deviations on file |
| 4. Evidence | Let CI collect the release evidence and prune the rules yearly. | First release ships with full evidence |

With existing code, freeze the old findings and keep new code clean. Do not fix everything at once, because every edit can add a fault. A [study of an NXP driver](https://repository.tudelft.nl/file/File_b2b8419b-0056-495e-92e6-267858ecffe5) concluded that full MISRA compliance could even have raised the number of faults.

### Waive a rule in writing

Departing from a Must, or from an If used rule that applies, takes one short record:

1. Write down the rule, the place in the code, the reason, the risk, what limits that risk, and an expiry date.
2. Get approval from a technical authority outside the project. [JPL](https://yurichev.com/mirrors/C/JPL_Coding_Standard_C.pdf) handles waivers the same way.
3. Keep the record next to the code and list it in the release report.
4. Let it expire at the next release unless someone renews it.
5. When the same reason comes up a third time, change the rule, or approve the case in advance with a [MISRA deviation permit](https://misra.org.uk/app/uploads/2021/06/MISRA-Compliance-2020.pdf).

Saving time is not an accepted reason. A waiver of a core rule needs two signatures: the head of the department and the safety manager.

### Match the effort to the risk

This split is our recommendation. Your safety plan takes precedence.

| Code | Rules that apply | Extra verification |
| --- | --- | --- |
| Safety-critical: ASIL C and D, DAL A and B | All Must and Should rules, plus the If used rules from the project profile | MC/DC coverage at ASIL D and DAL A, mutation tests (V-16), a sound analyser (V-14), a second reviewer, HIL tests |
| Other real-time code | The same rules | Branch coverage, worst-case timing on the target, SIL and HIL tests |
| Other code on the same target | The merge gate in chapter 10, plus N-08, S-02, S-16, TO-09, V-15 and V-17 to V-20. The memory and locking rules also apply wherever this code shares a core, memory or a lock with real-time code | Unit and SIL tests, and the timing of the real-time tasks while this code runs at full load |
| Host tools and simulation | V-07. If the output reaches the product, TO-09 as well | Tests against known results |

### Let people review what tools cannot

- Show tool findings in the merge request itself, not in a nightly list (V-07).
- Aim for 200 changed lines, at most 400, in fewer than 20 files. A [vendor study at Cisco](https://static1.smartbear.co/support/media/resources/cc/book/code-review-cisco-case-study.pdf) found the most defects per line in small reviews, and [Microsoft](https://microsoft.com/en-us/research/wp-content/uploads/2015/05/PID3556473.pdf) saw less useful feedback from 20 files on.
- Choose a reviewer who knows the code. In the same Microsoft study, 33% of a reviewer’s comments were useful on first contact with a part of the code, and about 67% by the third review of it.
- Add a second reviewer for safety-critical, concurrency and timing changes, and for every deviation.
- Answer within one working day. At [Google](https://sback.it/publications/icse2018seip.pdf), half of all reviews are finished in under 4 hours.
- Ask only the questions in [chapter 10](#10-checklists-for-merge-review-and-release). A tool checks the rest.

### Measure a few things

| Measure | First target | When it is missed |
| --- | --- | --- |
| Unexplained resets and overruns | None open at release | Stop the release (V-18) |
| Longest measured response time of each task | 10% of the deadline free at release, 20% at detailed design | Cut work from the task before adding features |
| Average CPU and RAM use | 30% free at release | Move or remove load before adding features |
| First answer in a review | Within one working day | Free up reviewers, or split the changes |
| Merge requests over 400 changed lines | Below 10% | Plan smaller steps |
| Expired deviations | None | Renew or fix them before the next merge |
| Unhelpful findings of a check | Below 10% | Repair the check or switch it off |
| Unstable tests | Each has an owner and a date | Take it out of the gate until it is repaired, so that a red build always means a fault |
| Late faults that a rule would have caught | Fewer every year | Use the list in the yearly rule review |

The time and memory margins are NASA Goddard’s guidance values ([GSFC-STD-1000](https://standards.nasa.gov/system/files/tmp/GSFC-STD-1000RevI_Approved_0.pdf), rule 3.07). The 10% limit on unhelpful findings is [Google’s](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf). The other targets are ours.

### Keep the list short

- The owner of this guide is Emre BALCI.
- Add a rule only when an incident or a hazard stands behind it. Give it a check, and try it on real code first.
- Once a year, compare the rules with the faults found in integration, HIL tests and the field. Then promote, demote or delete.
- Never reuse the ID of a deleted rule.

### Handle security separately

This guide covers timing and safety, not security. Where UN vehicle regulations apply, as in the EU, vehicles need approval under [UN R155](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:42021X0387) for cybersecurity and [UN R156](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:42021X0388) for software updates, and ISO/SAE 21434 is the engineering standard behind R155. Aircraft follow [DO-326A and DO-356A](https://www.rtca.org/security/). The [EU Cyber Resilience Act](https://eur-lex.europa.eu/eli/reg/2024/2847/oj/eng) leaves out type-approved vehicles and certified aircraft products. Service tools and ground equipment can still fall under it, so check each product with your legal team.

## Scope, tags and sources

These rules are for C++ in hard and firm real-time control software: automotive ECUs, flight control, engine control and actuation. In this domain a predictable worst case matters more than a fast average. The rules come from the resources in [Awesome Perf C++](https://fenbf.github.io/AwesomePerfCpp/) by Bartłomiej Filipek, public coding standards, flight and automotive codebases, and published accident reports. Each one is judged again for real-time control.

The baseline is C++17, the version that MISRA C++:2023 is written for. Features of newer standards are marked, and each needs a permit (V-13).

The priority of a rule says whether you have to follow it. Its tag says what you gain:

| Tag | Meaning |
| --- | --- |
| RT+ | Makes timing more predictable, bounds the worst-case execution time (WCET), or protects a safety function. |
| QA | Improves quality, maintainability or evidence. It has no direct effect on timing. |
| TP | Improves average speed only. Use it where it does not make timing less predictable. |
| RT− | Common performance advice that harms determinism or certifiability. The rule says when to avoid it or how to contain it. |

Standard names are abbreviated as follows:

- **MISRA:** MISRA C++:2023 with Technical Corrigendum 1 (2026)
- **AUTOSAR:** AUTOSAR C++14 Guidelines, read in release R17-03. AUTOSAR withdrew them in release R23-11 and now points to MISRA C++:2023, so use them for legacy code only.
- **JSF:** JSF AV C++ Coding Standards (2005)
- **26262:** ISO 26262:2018, mostly Part 6
- **178C:** DO-178C with its supplements DO-331 to DO-333, and DO-330 for tools
- **CG** and **CERT:** C++ Core Guidelines and SEI CERT C++

MISRA, AUTOSAR and JSF rule numbers were checked in December 2026 against public rule lists. ISO 26262 and DO-178C references come from general knowledge. Use the licensed texts for any compliance claim.

Not every source could be read in full. Conference talks were read through their slides, abstracts and related papers, not the videos. For paid books, only the public tables of contents and samples were read. The appendix records what was read for each source, and lists the IDs of rules that were merged into others.

### Abbreviations

| Short form | Meaning |
| --- | --- |
| RT, non-RT | Real-time code, which has a deadline, and all other code |
| WCET | Worst-case execution time |
| MIL, SIL, HIL | Tests with a simulated plant and, in this order, the model, the compiled software or the real controller. In this guide SIL never means safety integrity level. |
| ASIL, DAL | The safety levels of ISO 26262 (A to D, D is the strictest) and of DO-178C (E to A, A is the strictest) |
| MC/DC | Modified condition/decision coverage |
| ASan, UBSan, TSan, RTSan | Compiler sanitizers that find memory errors, undefined behaviour, data races, and calls that can block a real-time thread |
| FTTI | Fault-tolerant time interval: how long a fault may last before it can become a hazard |
| E2E | End-to-end protection of a message, from the sending to the receiving software |
| LET | Logical Execution Time: every task reads and writes at fixed instants |
| SPSC, SPMC | Queues with one producer and one consumer, or one producer and several consumers |
| SMT, TLB, NUMA | Several hardware threads on one core; the cache for address translations; memory whose speed depends on the core |
| MPU, MMU | Hardware that protects memory regions, or maps and protects memory pages |
| ISR, IRQ, DMA | Interrupt handler; interrupt request; hardware that copies data without the CPU |
| HAL, BSP | Hardware abstraction layer; the start-up code and drivers supplied for one board |
| PTP, gPTP | Protocols that synchronise clocks over a network |
| PGO, LTO | Profile-guided and link-time optimisation |

## 1. Core principles

Treat timing as a requirement with a number, and design for the worst case first: a path that is slower but constant beats one that is faster on average but varies.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| P-01 | Must | State every timing requirement as a number ("step() completes in ≤ X µs worst case on target Y"). For every timing test, report the full distribution over several runs (minimum, p50, p99, maximum), never only the mean, and explain every outlier. | You cannot test or close an optimisation that has no pass/fail limit. Averages hide the rare slow cycle that misses a deadline: in Godbolt’s example, the structure with the best average had the worse tail. Outliers reveal interference. | RT+ | [Adelstein-Lelbach, CppCon 2015](https://github.com/CppCon/CppCon2015); [Bakhvalov ch. 2](https://github.com/dendibakh/perf-book); [Godbolt, C++Now 2026](https://hudson-trading.github.io/its-about-time); [Google Benchmark](https://github.com/google/benchmark) |
| P-02 | Should | Prefer techniques that narrow the gap between best and worst case, even when they cost some average speed. | Branchless code, fixed trip counts and static memory take the same time on every input. A WCET bound is set by the slowest path, not the typical one. | RT+ | [Slotin, Branchless](https://en.algorithmica.org/hpc/pipelining/branchless/); [Lemire, mispredicted branches](https://lemire.me/blog/2019/10/15/mispredicted-branches-can-multiply-your-running-times/) |
| P-03 | Should | Optimise only code that measurements show is on the critical timing path. Keep everything else simple and idiomatic. | Clever code outside the critical path does not change system timing, but it adds defects and verification cost. Compilers optimise simple code well. | RT+ | [Core Guidelines Per.1–Per.6](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-performance); [Turner, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016) |
| P-04 | Should | Treat the memory hierarchy as part of the timing model. A WCET figure measured only with warm caches is not a bound. | In Ostrovsky's tests a loop doing 1/16 of the work took the same time as the full loop, because memory set the cost. Cache state can change execution time more than instruction count does. | RT+ | [Gallery of Processor Cache Effects](https://igoro.com/archive/gallery-of-processor-cache-effects/); [Giesen, cache levels](https://fgiesen.wordpress.com/2016/08/07/why-do-cpus-have-multiple-cache-levels/) |
| P-05 | Optional | Estimate cost in cycles and cache lines touched, not in big-O alone. | Operation counts can be off by orders of magnitude, because cache misses, overlap and branch behaviour dominate. For small N a linear scan often beats a tree. | RT+ | [Slotin, Complexity Models](https://en.algorithmica.org/hpc/complexity/); [Carruth, CppCon 2014](https://github.com/CppCon/CppCon2014) |
| P-06 | Should | Design from the data. Know the sizes, rates and access patterns of what each task transforms, and the cost of each operation on the target. | Most timing problems in control code are data-layout problems. Modelling software on real-world object hierarchies hides them. | RT+ | [Acton, CppCon 2014](https://www.youtube.com/watch?v=rX0ItVEVjHc) via [Overload 167](https://accu.org/journals/overload/30/167/teodorescu); [Meyers, CPU Caches](https://www.aristeia.com/TalkNotes/codedive-CPUCachesHandouts.pdf) |
| P-07 | Should | Treat any hand-derived timing model as a hypothesis. Confirm it on the target hardware with the qualified compiler and flags. | Out-of-order effects are not practical to predict by hand, and speedups do not carry over between compilers, versions or CPUs. | RT+ | [Gallery of Processor Cache Effects](https://igoro.com/archive/gallery-of-processor-cache-effects/); [Core Guidelines Per.6](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rper-measure) |
| P-08 | Should | Use profilers and benchmarks to find and explain timing. Use static or measurement-based WCET analysis as the certification evidence. | Profiles show averages and benchmarks show observed maxima (high-water marks), not guarantees. Only a WCET analysis gives an upper bound. | RT+ | [Linux perf tutorial](https://perfwiki.github.io/main/tutorial/); [Tracy](https://github.com/wolfpld/tracy) |
| P-09 | Should | Do as little as possible in the cycle: no copies, no work that is not needed, parsing deferred, and everything that can be computed at init or compile time moved there. | Every removed operation lowers both the average and the WCET. GNU grep is fast mainly because it avoids touching most bytes. | RT+ | [Haertel, why GNU grep is fast](https://lists.freebsd.org/pipermail/freebsd-current/2010-August/019310.html); [Core Guidelines Per.11](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rper-Comp) |
| P-10 | Should | Accept the small, constant cost of checks that turn undefined behaviour into a defined stop: a hardened library, an always-on assert macro, bounds checks. Design the response to that stop per function (safe state, watchdog, degraded mode; see MO-03). | A bounded check is analysable. Undefined behaviour is not. A failed check in a hardened library ends the program, so that ending must lead to a planned safe state. | RT+ | [Filipek, C++26 hardening](https://www.cppstories.com/2026/hardening-experiments/); [Filipek, C++26 contracts](https://www.cppstories.com/2026/cpp26_contracts/) |
| P-11 | Should | Set timing budgets and the memory strategy in the software architecture, not in late tuning. | Data organisation, API shape and allocation strategy fix the best achievable timing. Later tuning cannot recover what the design locked in. | RT+ | Pikus, Design for Performance (CppCon 2018); Romeo, Practical DOD (CppCon 2025) |
| P-12 | Optional | Design interfaces around batches (one call per frame or per signal block, taking spans), not one call per element. Do not expose implementation details. | Per-element APIs block vectorisation and layout changes, and an API that leaks its structure freezes a slow implementation. Batch cost is also easier to bound. | RT+ | Pikus, Design for Performance (CppCon 2018) |
| P-13 | Should | Confine intrinsics, inline assembly and platform tricks to small, encapsulated, separately reviewed modules behind a portable interface. | Non-portable code stays contained, testable and replaceable, and the rest of the code base stays analysable. AUTOSAR wants assembly encapsulated and documented. MISRA C++:2023 bans it (rule 10.4.1), so these modules need a permit (V-13). | RT+ | Pikus (CppCon 2018); Krzikalla, std::simd CFD (CppCon 2024) |

## 2. Memory management

Obtain all memory before the control loop starts. During operation, make zero heap calls, keep every page resident, and prove both properties in CI.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| M-01 | Must | After start-up, no real-time task allocates or frees memory. That rules out new, delete, malloc and free, and everything that allocates inside: a growing std::vector, std::string, std::function with large captures, node containers. Hand objects that are no longer needed to another thread for destruction. Other threads may allocate, but only from a heap with a fixed limit that cannot stop a real-time task when it runs out. On a controller with one heap and no memory protection, nobody allocates. | Allocator latency is unbounded. It can take locks, call the OS, fragment memory and do cleanup work at unpredictable times. Freeing is no better, and the destructor of a large object can cascade. In Fog's test, ten push\_backs caused seven reallocations. | RT+ | [Fog §7.1, §10.7, ch. 18](https://www.agner.org/optimize/optimizing_cpp.pdf); [Bakhvalov 8-3](https://github.com/dendibakh/perf-book); [Talbot, CppCon 2018](https://www.youtube.com/watch?v=EovBkh9wDnM); [Cook slides](https://www.smallake.kr/wp-content/uploads/2023/04/When-a-Microsecond-Is-an-Eternity-Carl-Cook-CppCon-2017.pdf); [farbot](https://github.com/hogliux/farbot) |
| M-02 | Must | Size every container at compile time or at init: std::array, a fixed-capacity vector (static\_vector, ETL), or a vector reserved at init. Check every push and pool request: running out is a detected fault with a defined response, never a silent heap fallback. | A small-buffer container that falls back to the heap brings back the nondeterminism it was meant to remove. Fixed capacity also makes the memory budget a link-time fact. | RT+ | [Carruth, Hybrid Data Structures, CppCon 2016](https://www.youtube.com/watch?v=vElZc6zSIXM); [Wicht, vector/list/deque](https://baptiste-wicht.com/posts/2012/12/cpp-benchmark-vector-list-deque.html); [ETL documentation](https://www.etlcpp.com/docs/); [F´ memory management](https://fprime.jpl.nasa.gov/devel/docs/user-manual/framework/memory-management/) |
| M-03 | Should | Embed fixed-capacity storage inside objects (std::array plus a count) instead of std::vector members or vector of unique\_ptr. | This removes one allocation per object and keeps related data in one cache-friendly block. | RT+ | [Talbot, CppCon 2018](https://www.youtube.com/watch?v=EovBkh9wDnM); [Romeo, CppCon 2025](https://www.youtube.com/watch?v=SzjJfKHygaQ) |
| M-04 | If used | Where allocator-aware containers are needed, give them a std::pmr::monotonic\_buffer\_resource or pool resource over a static buffer, with std::pmr::null\_memory\_resource() as upstream. Use pmr-aware element types (std::pmr::string). | Allocation becomes a pointer bump. When the arena is full, null\_memory\_resource throws, and without exceptions that ends the program, so prove the size at build time as in the sample. A monotonic resource never reclaims, so reserve containers or budget for abandoned buffers. | RT+ | [Filipek, PMR hacking](https://www.cppstories.com/2020/06/pmr-hacking.html/); [Amini, CppCon 2022](https://www.youtube.com/watch?v=Ctfbs6UVJ9Y) |
| M-05 | Optional | Keep same-sized objects in pools allocated at startup, and link them with small integer indices rather than pointers. Range-check every index. | One contiguous block caches well and has no per-object overhead. Indices survive relocation, are half the size of pointers on 64-bit targets, and are easy to check. | RT+ | [Fog §10.6–10.7](https://www.agner.org/optimize/optimizing_cpp.pdf); [Carruth, CppCon 2016](https://www.youtube.com/watch?v=vElZc6zSIXM) |
| M-06 | Should | Reuse buffers across cycles: clear and refill a container passed by reference, and keep long-lived worker objects (parsers, filters, contexts) instead of creating them per call. | Returning fresh containers each cycle loses their capacity and reallocates. Reuse gives zero allocations in steady state. | RT+ | [Talbot, CppCon 2018](https://www.youtube.com/watch?v=EovBkh9wDnM); [simdjson basics](https://github.com/simdjson/simdjson) |
| M-07 | If used | On Linux and other systems with paged memory, lock and pre-fault everything before the RT loop starts. With glibc, first stop the allocator from trimming or using mmap (mallopt M\_TRIM\_THRESHOLD=-1, M\_MMAP\_MAX=0). Then call mlockall(MCL\_CURRENT \| MCL\_FUTURE) and touch one byte per page of every buffer and thread stack. | The OS maps pages lazily, so the first touch of each 4 KiB page costs a minor page fault of roughly 1 to several µs. Without the mallopt calls, freed memory goes back to the OS and faults in again later. | RT+ | [Bakhvalov 12-4, Low-Latency Tuning](https://github.com/dendibakh/perf-book); [ROS 2: real-time background](https://design.ros2.org/articles/realtime_background.html) |
| M-08 | If used | Never call munmap, mprotect or madvise on the RT path. Disable transparent huge pages and automatic NUMA balancing on RT cores. | Address-space changes make the kernel send TLB-shootdown interrupts to every core running the process. Bakhvalov shows NUMA balancing flooding an RT core with them. | RT+ | [Bakhvalov 12-4](https://github.com/dendibakh/perf-book) |
| M-09 | Optional | Keep each task's working set within the TLB's reach. Adopt huge pages only after measuring them on the target. | TLB misses add page walks. Huge pages usually gain 10–15%, but Slotin shows one layout running about 10x slower with them because of cache-set conflicts. | RT+ | [Slotin, Memory Paging](https://en.algorithmica.org/hpc/cpu-cache/paging/); [Bakhvalov 8-5](https://github.com/dendibakh/perf-book) |
| M-10 | Must | Bound the stack of every task statically. Do not use recursion or put large arrays on small task stacks. Make -Wstack-usage=N (GCC), -Walloca and -Wvla errors, and add up the deepest call chain from the -fstack-usage output. | Stack overflow is a crash, and stack use must be shown in the resource-usage analysis. Recursion makes stack depth depend on the data. -fstack-usage alone only writes a report, and one large frame can jump over a small guard region. | RT+ | [Fog §7.18, ch. 18](https://www.agner.org/optimize/optimizing_cpp.pdf); [Bakhvalov, Memory Profiling](https://easyperf.net/blog/2024/02/12/Memory-Profiling-Part1); [Compiler Explorer](https://godbolt.org/); [GCC warning options](https://gcc.gnu.org/onlinedocs/gcc-16.2.0/gcc/Warning-Options.html); [Topi, CppCon 2026](https://raw.githubusercontent.com/CppCon/CppCon2026/main/Presentations/Memory_Safety_on_a_Microcontroller.pdf) |
| M-12 | Must | Prove in CI that no real-time thread allocates or frees memory after start-up. In test builds, replace the global operator new and delete, aligned forms included, with versions that count per thread or trap, and require zero for every real-time thread. Run an allocation tracer such as heaptrack on integration runs. | Code review cannot catch a hidden allocation inside a library call. A counter that must read zero is a test that can fail. | RT+ | [Filipek, PMR hacking](https://www.cppstories.com/2020/06/pmr-hacking.html/); [heaptrack](https://github.com/KDE/heaptrack); [Adelstein-Lelbach, CppCon 2015](https://github.com/CppCon/CppCon2015) |
| M-13 | Should | Keep general-purpose allocators (mimalloc, TCMalloc, tbbmalloc) out of RT partitions, even when they advertise bounded time. For mode changes that need dynamic memory, use a scoped arena that is released in one step. | mimalloc's bound holds only up to the OS calls it makes, and it reserves arenas of about 1 GiB. A scoped arena has a known teardown cost. | RT− if used in RT path | [mimalloc](https://github.com/microsoft/mimalloc); [gperftools](https://github.com/gperftools/gperftools) |
| M-14 | Should | Do not use std::shared\_ptr or other reference counting on RT paths. Create owners (unique\_ptr or static objects) at init and pass plain references. | Copying a shared\_ptr performs atomic count updates, 2.5–5x the plain operation in Alexandrescu's measurements, and the destruction time is unpredictable. | RT+ | [Fog §7.9](https://www.agner.org/optimize/optimizing_cpp.pdf); [Alexandrescu, CppCon 2014](https://github.com/CppCon/CppCon2014); [C++ Best Practices](https://github.com/cpp-best-practices/cppbestpractices/blob/master/08-Considering_Performance.md) |
| M-15 | If used | On GPU-accelerated targets, allocate all device and pinned host buffers once at init. Never call cudaMalloc/cudaFree or construct buffers inside the frame loop. | Device allocation is expensive and pinned memory is scarce. | RT+ | [CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/) |

```cpp
// Init phase, in main(): an arena over static storage.
// It can never reach the heap, and its size is checked at build time.
alignas(64) static std::byte arena[64 * 1024];
static_assert(kMaxTracks * sizeof(Track) + 64 <= sizeof arena);
std::pmr::monotonic_buffer_resource mr{arena, sizeof arena,
                                       std::pmr::null_memory_resource()};
std::pmr::vector<Track> tracks{&mr};
tracks.reserve(kMaxTracks);   // the only growth, done at init
```

## 3. Data layout and caches

Lay out data for each task's access pattern: contiguous, compact, hot fields together, and small enough to stay in the private caches of the core that runs the task.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| D-01 | Should | Choose containers in this order: std::array, then a fixed-capacity vector, then a sorted vector. Keep std::list, std::map, std::set and std::unordered\_map off hot and RT paths. | Node containers allocate per element and chase pointers, so each hop can be a cache miss and timing depends on heap history. In Gross's trading system a sorted vector beat std::map. | RT+ | [Wicht, vector/list/deque](https://baptiste-wicht.com/posts/2012/12/cpp-benchmark-vector-list-deque.html); [Barczak, Container Study](http://www.joshbarczak.com/blog/?p=525); [Gross, CppCon 2024](https://www.youtube.com/watch?v=sX2nF1fW7kI) |
| D-02 | Optional | For small collections, use a linear scan over a fixed array. Measure the crossover against binary search on the target. | Barczak found linear search beat trees up to about 200 elements when lookups hit, and about 20 when they miss. A scan of fixed N has a fixed, easily analysed cost. | RT+ | [Barczak](http://www.joshbarczak.com/blog/?p=525); [Gross, CppCon 2024](https://www.youtube.com/watch?v=sX2nF1fW7kI) |
| D-03 | Optional | Store lookup keys in their own dense sorted array, separate from the values. For tables searched every cycle, use a fixed-step search: branchless binary search with a constant iteration count, Eytzinger order, or a perfect hash generated at build time. | Each search then takes the same number of steps (about log2 n) whatever the key, and only matching values are fetched. | RT+ | [Slotin, Optimizing Binary Search, CppCon 2022](https://www.youtube.com/watch?v=1RIPMQQRBWk); [Slotin, Binary Search](https://en.algorithmica.org/hpc/data-structures/binary-search/); [Barczak](http://www.joshbarczak.com/blog/?p=525) |
| D-04 | If used | If a hash table is used on an RT path, make it flat (open addressing), size it once at init, cap its load factor, and never let it rehash. Use a tested hash function, document the maximum probe length, and never let output depend on iteration order. | Rehashing is an unbounded allocation spike. A poor in-house hash gave about 1,000 collisions where good hashes gave fewer than 10. Abseil randomises iteration order on purpose, so order varies between runs. | RT+ | [Kulukundis, CppCon 2019](https://www.youtube.com/watch?v=JZE3_0qvrMg); [Skarupke, fastest hashtable](https://probablydance.com/2017/02/26/i-wrote-the-fastest-hashtable/); [Pranckevičius, hash tests](https://aras-p.info/blog/2016/08/02/Hash-Functions-all-the-way-down/) |
| D-05 | Should | Traverse memory in storage order: for row-major arrays, put the last index in the innermost loop. | Sequential access uses whole cache lines and triggers the hardware prefetcher. Doumler measured column-wise traversal up to about 40x slower. | RT+ | [Meyers, CPU Caches](https://www.aristeia.com/TalkNotes/codedive-CPUCachesHandouts.pdf); [Doumler, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Core Guidelines Per.19](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-performance) |
| D-06 | Optional | Split hot and cold data. Move fields that hot loops never read (diagnostics, names, colour) into a separate array. Replace per-object state flags with one array per state, instead of scanning every object to test a flag. | Each probe loads a whole 64-byte line, so cold bytes waste bandwidth. A boolean flag usually means there are two kinds of object. | RT+ | [Black, DOD by example](https://nikitablack.github.io/post/data_oriented_design_by_example/); [Meyers](https://www.aristeia.com/TalkNotes/codedive-CPUCachesHandouts.pdf); [Acton, CppCon 2014](https://www.youtube.com/watch?v=rX0ItVEVjHc); [Bakhvalov 8-2](https://github.com/dendibakh/perf-book) |
| D-07 | Optional | Choose between array-of-structs and struct-of-arrays from measured access patterns: SoA when hot loops read one or two fields across many objects, AoS when a function uses all fields of one object. | Black measured about 30% gain from SoA when one field was read, and none when most fields were used. | TP | [Black](https://nikitablack.github.io/post/data_oriented_design_by_example/); [Romeo, CppCon 2025](https://www.youtube.com/watch?v=SzjJfKHygaQ); [Slotin, AoS and SoA](https://en.algorithmica.org/hpc/cpu-cache/aos-soa/) |
| D-08 | Optional | Keep one homogeneous container per concrete type and process each in a batch. Avoid containers of polymorphic base pointers in hot loops. | Mixed-type iteration causes cache misses, unpredictable indirect calls and per-element branches. Splitting by type turns type tests into structure. | RT+ | [Romeo, CppCon 2025](https://www.youtube.com/watch?v=SzjJfKHygaQ); [Godbolt, Path Tracing, CppCon 2019](https://www.youtube.com/watch?v=HG6c4Kwbv4I); [Meyers](https://www.aristeia.com/TalkNotes/codedive-CPUCachesHandouts.pdf) |
| D-09 | Optional | Order struct members from largest to smallest alignment and lock the layout with static\_assert on sizeof and alignof. | This removes padding, so fewer lines are touched per object, and catches layout drift between compilers. | TP | [Doumler, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Slotin, Alignment](https://en.algorithmica.org/hpc/cpu-cache/alignment/) |
| D-10 | Should | Align hot objects and SIMD buffers to 64 bytes so no access straddles two cache lines. Do not use packed structs or casts to wider types on the RT path. Unpack wire formats once, at the boundary, field by field, with the byte order converted, through the helper of L-09. | A split access needs two fetches. Unaligned loads are slower on some cores and raise SIGBUS on some ARM targets. | RT+ | [Doumler, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Bakhvalov 12-2](https://github.com/dendibakh/perf-book); [Pranckevičius, more hash tests](https://aras-p.info/blog/2016/08/09/More-Hash-Function-Tests/) |
| D-11 | Optional | Do not give large arrays a power-of-two row size or stride. Pad the leading dimension (for example 256 to 264). | Lines at power-of-two strides map to the same cache sets and evict each other. Slotin measured a stride of 256 about 10x slower than 257, and Fog measured a 512×512 transpose about 6x slower. | RT+ | [Slotin, Cache Associativity](https://en.algorithmica.org/hpc/cpu-cache/associativity/); [Fog §10.10](https://www.agner.org/optimize/optimizing_cpp.pdf); [Ostrovsky](https://igoro.com/archive/gallery-of-processor-cache-effects/) |
| D-12 | Should | Give each control task a documented data budget below the size of the private cache (L1 or L2) of its core, and check it with static\_assert. | Once a working set passes a cache level, every access pays the next level's latency, so timing steps up as data grows. | RT+ | [Ostrovsky](https://igoro.com/archive/gallery-of-processor-cache-effects/) |
| D-14 | Optional | Use std::mdspan (C++23) with static extents over static storage for fixed-size matrices. Encode contiguity at compile time (layout\_right or a padded layout), not layout\_stride, and keep views trivially copyable. | mdspan allocates nothing, and static extents shrink it from 24 to 8 bytes. With layout\_stride every stride is a runtime value, so the compiler cannot vectorise. | RT+ | [Filipek, mdspan](https://www.cppstories.com/2025/cpp23_mdspan/); [Bacherikov, CppCon 2023](https://www.youtube.com/watch?v=9fRnSQkpNGg) |

```cpp
struct alignas(64) FilterState {
    std::array<float, 8> x{};
    std::array<float, 4> y{};
    std::uint32_t        mode{0};
};
static_assert(sizeof(FilterState) == 64);   // exactly one cache line
```

## 4. Concurrency and multicore

Share as little mutable data as possible, never block an RT thread, and pass data between tasks through bounded, pre-allocated, wait-free queues. Treat every shared hardware resource as an interference channel that must be measured.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| C-01 | Must | Give every mutable object one owning task, and keep data private or immutable first. Share mutable data only at defined hand-off points, and merge per-thread results there. Never let two threads write neighbouring bit-fields: they share one memory location. | An uncontended atomic read-modify-write costs roughly 10x a plain operation, and contention adds another 4–6x. Fewer shared writes mean fewer blocking and priority-inversion chances. | RT+ | [Giesen, atomics and contention](https://fgiesen.wordpress.com/2014/08/18/atomics-and-contention/); [Fog ch. 11](https://www.agner.org/optimize/optimizing_cpp.pdf); [Bakhvalov 13-6](https://github.com/dendibakh/perf-book) |
| C-02 | Should | Give data written by different threads or cores its own cache line, through one project constant per target: 64 on x86, 128 on Apple silicon or where adjacent-line prefetch matters. Check it with static\_assert. | Ostrovsky's four threads sharing one line took 4.3 s, against 0.28 s on separate lines. The standard constant std::hardware\_destructive\_interference\_size changes with the compiler and its tuning flags, so never put it in a header that several binaries share. | RT+ | [Ostrovsky](https://igoro.com/archive/gallery-of-processor-cache-effects/); [Pikus, CppCon 2017](https://github.com/CppCon/CppCon2017); [GCC: -Winterference-size](https://gcc.gnu.org/onlinedocs/gcc-16.2.0/gcc/Warning-Options.html); [folly Align.h](https://raw.githubusercontent.com/facebook/folly/main/folly/lang/Align.h) |
| C-03 | Must | Never let an RT thread wait without a proven bound: no std::mutex (not even try\_lock), condition variable, blocking semaphore, std::atomic::wait or notify, future.get() or synchronous call into another task. Exchange data through a queue or a latest-value buffer instead. Where a lock cannot be avoided, use only the kind that the table “Which lock is allowed” permits, and count the critical section in the response-time analysis (AR-10). Keep these few primitives in one small reviewed component. | Blocking adds latency and jitter the task cannot control. Raw primitives scattered through application code make local reasoning about timing impossible. On Linux, std::mutex gives no priority inheritance, unlocking or notifying may need a system call to wake the waiter, and glibc’s condition variables wake threads by waiting time, not priority. librtpi provides correct replacements. | RT+ | [Parent, C++ Seasoning](https://sean-parent.stlab.cc/presentations/2013-09-11-cpp-seasoning/cpp-seasoning.pdf); [Core Guidelines Per.30](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-performance); [F´ component and port selection](https://fprime.jpl.nasa.gov/devel/docs/user-manual/framework/component-and-port-selection/); [librtpi](https://github.com/linux-rt/librtpi); [Doumler: using locks in real-time audio safely](https://timur.audio/using-locks-in-real-time-audio-processing-safely) |
| C-04 | Should | Pass data between RT and non-RT tasks through a fixed-capacity single-producer/single-consumer ring buffer over a static array. Load the peer's index with acquire and store your own with release. Cache the peer's index locally. Decide and document what happens when the queue is full or empty (return false, overwrite, drop or assert) and which side is wait-free. An RT producer never blocks on a full queue. Size the capacity for the longest gap between drains: producer rate × worst-case consumer delay, plus margin. | The queue is wait-free, allocation-free and bounded per operation. Overwriting old entries keeps the producer wait-free but loses ordering. Caching the peer index cut cache misses from about 350M to 15M in Rigtorp's test. | RT+ | [Rigtorp, ring buffer](https://rigtorp.se/ringbuffer/); [Gross, CppCon 2024](https://www.youtube.com/watch?v=sX2nF1fW7kI); [farbot](https://github.com/hogliux/farbot); [FPP User’s Guide](https://nasa.github.io/fpp/fpp-users-guide.html) |
| C-05 | Should | Prefer wait-free designs (SPSC queues, double buffering, read-mostly snapshots) over lock-free retry loops on the RT side. | Lock-free only guarantees that some thread progresses. A compare-and-swap retry loop can starve one thread without bound. | RT+ | [Pikus, CppCon 2017](https://github.com/CppCon/CppCon2017); [McKenney, CppCon 2016](https://github.com/CppCon/CppCon2016); [Core Guidelines CP.100](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rconc-lockfree) |
| C-06 | Must | static\_assert(std::atomic\<T>::is\_always\_lock\_free) for every atomic used on an RT path. | std::atomic may fall back to a hidden lock depending on size and alignment. A 12-byte struct was not lock-free on x86. | RT+ | [Pikus, CppCon 2017](https://github.com/CppCon/CppCon2017) |
| C-07 | Must | Use the atomic member functions (load, store, fetch\_add, compare\_exchange) with an explicit memory\_order that documents intent. Never write x = x + 1 on an atomic. Publish data with a release store and an acquire load on one designated atomic; use seq\_cst only when a total order is really needed. | x = x + 1 is a separate atomic read and atomic write: a lost-update race that compiles cleanly. | RT+ | [Pikus, CppCon 2017](https://github.com/CppCon/CppCon2017); [Core Guidelines CP.100–102](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#SScp-free) |
| C-08 | Should | Write lock-free code against the C++ memory model, not against x86 store ordering, and test it on the weakly ordered target (ARM, PowerPC). | Store buffers and invalidation queues let other cores see writes out of order. Code that works on x86 can fail silently on automotive and avionics processors. | RT+ | [Giesen, cache coherency primer](https://fgiesen.wordpress.com/2014/07/07/cache-coherency/); [Al Bahra & Khuong, CppCon 2019](https://www.youtube.com/watch?v=N07tM7xWF1U) |
| C-11 | If used | Use std::counting\_semaphore (C++20) only for signalling where unfair wake order is acceptable. Never treat try\_acquire\_for as a deadline, and handle spurious try\_acquire failure. | The standard gives no FIFO guarantee, untimed try\_acquire may fail spuriously, and the OS may resume a timed waiter late. | RT− if misused | [Filipek, semaphores](https://www.cppstories.com/2026/semaphore/) |
| C-12 | Should | Pin each RT thread, then choose one deployment per core: either one RT thread owns an isolated core, or several RT tasks share the core with priorities by deadline and a schedulability analysis (AR-10). In both cases keep the OS, interrupts, kernel threads and other processes off RT cores. | Migrations and context switches flush caches, TLBs and branch history. Bakhvalov shows pinning plus priority bringing migrations and context switches to zero. | RT+ | [Bakhvalov, Appendix A](https://github.com/dendibakh/perf-book); [Fog §11.1](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| C-13 | If used | Disable SMT (hyper-threading) on RT cores, or leave the sibling hardware thread idle. | SMT siblings share pipeline, caches and TLB, and the CPU cannot prioritise one sibling over the other. | RT+ | [Bakhvalov 3-5](https://github.com/dendibakh/perf-book); [Fog §3.14](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| C-15 | If used | On hybrid CPUs, bind RT work to one core type and test on that core type. Do not assume threads scale. | Core types differ in speed, and real applications scaled far below linear (about 6x on 16 threads in Bakhvalov's study). | RT+ | [Bakhvalov 13-4](https://github.com/dendibakh/perf-book); [Bakhvalov, thread count scaling](https://easyperf.net/blog/2024/05/10/Thread-Count-Scaling-Part1) |
| C-16 | Should | Do not use work-stealing schedulers, concurrent containers or dynamic OpenMP scheduling in hard-RT partitions. Use static, priority-assigned tasks. For worker pools, prefer fixed pre-created work items scheduled by flag over queues of heap-allocated tasks. | Dynamic scheduling allocates and makes execution order non-deterministic, which defeats the response-time analysis (AR-10). | RT− if used | [oneTBB](https://github.com/uxlfoundation/oneTBB); [Bisqwit, OpenMP](https://bisqwit.iki.fi/story/howto/openmp/); [Maniscalco, CppCon 2024](https://www.youtube.com/watch?v=oj-_vpZNMVw) |
| C-17 | If used | Keep deferred reclamation (hazard pointers, RCU) off the RT thread. Create hazard pointers at init, retire and reclaim on a non-RT thread or at a bounded synchronous point, and bound the amount retired per cycle. | Reclamation frees memory and can cause latency spikes. Folly uses an optional dedicated reclamation thread for this reason. The facility planned for C++26 sets no limit on the number of unreclaimed objects. | RT+ | [Wong, McKenney, Michael, CppCon 2021](https://www.youtube.com/watch?v=ZrQ7dk5OXJU); [P2530R3](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2023/p2530r3.pdf) |
| C-18 | Should | Use volatile only for memory-mapped hardware registers, never for communication between threads. | volatile prevents some optimisations but gives no atomicity or ordering between threads. | RT+ | [Fog §7.1](https://www.agner.org/optimize/optimizing_cpp.pdf); [Wikibooks, Optimizing C++](https://en.wikibooks.org/wiki/Optimizing_C%2B%2B); [Core Guidelines CP.8, CP.200](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rconc-volatile) |

### Which lock is allowed

| Who shares the data | Use | Condition |
| --- | --- | --- |
| Real-time tasks on the same core | A mutex with priority inheritance or a priority ceiling | Count the longest time it is held as blocking time in AR-10. Never use a spinlock here: a spinning task of high priority can keep the lock holder from ever running. |
| Real-time tasks on different, dedicated cores | The same mutex, or a spinlock | Keep the locked section to a few lines whose run time you have measured. Spin on a relaxed load with a pause instruction. |
| A real-time task and a normal thread | No lock: a queue (C-04) or the triple buffer below | If a framework forces a lock on you, the real-time side only calls try\_lock and never waits. Treat a failed try as “no new data” and apply the age limit of IN-03. |
| An interrupt handler and a task | A lock-free atomic, a queue, or that interrupt switched off for a moment | Measure the longest time with the interrupt off and count it in AR-10 (MC-01, MC-02). |

The spinlock form follows [Rigtorp](https://rigtorp.se/spinlock/), and the try\_lock rule follows [Doumler](https://timur.audio/using-locks-in-real-time-audio-processing-safely). The [PREEMPT\_RT documentation](https://docs.kernel.org/core-api/real-time/differences.html) warns against spinlocks in general, so keep them to dedicated cores.

### Queue and triple buffer in code

Use a queue when every message counts:

```cpp
template <class T, std::size_t N>          // one producer, one consumer
class SpscQueue {
    static_assert(N > 0 && (N & (N - 1)) == 0, "N must be a power of two");
    static_assert(std::is_trivially_copyable_v<T>);
    static_assert(std::atomic<std::size_t>::is_always_lock_free);   // C-06
    alignas(64) std::atomic<std::size_t> head_{0};   // written by producer
    std::size_t tailCache_{0};                       // producer's tail copy
    alignas(64) std::atomic<std::size_t> tail_{0};   // written by consumer
    std::size_t headCache_{0};                       // consumer's head copy
    alignas(64) std::array<T, N> buf_{};
public:
    [[nodiscard]] bool push(const T& v) noexcept {
        const auto h = head_.load(std::memory_order_relaxed);
        if (h - tailCache_ == N) {
            tailCache_ = tail_.load(std::memory_order_acquire);
            if (h - tailCache_ == N) { return false; }   // full: see C-04
        }
        buf_[h & (N - 1)] = v;
        head_.store(h + 1, std::memory_order_release);
        return true;
    }
    [[nodiscard]] std::optional<T> pop() noexcept {
        const auto t = tail_.load(std::memory_order_relaxed);
        if (t == headCache_) {
            headCache_ = head_.load(std::memory_order_acquire);
            if (t == headCache_) { return std::nullopt; }   // empty
        }
        const T v = buf_[t & (N - 1)];
        tail_.store(t + 1, std::memory_order_release);
        return v;
    }
};
```

Use a triple buffer when only the newest value matters. Neither side ever waits, and the reader never sees a half-written value:

```cpp
// Latest value: one writer, one reader, both wait-free
template <class T>
class LatestValue {
    static_assert(std::is_trivially_copyable_v<T>);
    static_assert(std::atomic<std::uint8_t>::is_always_lock_free);   // C-06
    static constexpr std::uint8_t kFresh = 4;   // the middle slot is unread
    struct alignas(64) Slot { T value{}; };
    std::array<Slot, 3> slot_{};
    alignas(64) std::atomic<std::uint8_t> middle_{1};
    alignas(64) std::uint8_t back_{0};          // writer only
    alignas(64) std::uint8_t front_{2};         // reader only
public:
    void write(const T& v) noexcept {
        slot_[back_].value = v;
        back_ = middle_.exchange(static_cast<std::uint8_t>(back_ | kFresh),
                                 std::memory_order_acq_rel) & 3u;
    }
    // Returns true if the value is new. If not, it gives the old one again.
    [[nodiscard]] bool read(T& out) noexcept {
        const auto middle = middle_.load(std::memory_order_relaxed);
        const bool fresh = (middle & kFresh) != 0;
        if (fresh) {
            front_ = middle_.exchange(front_,
                                      std::memory_order_acq_rel) & 3u;
        }
        out = slot_[front_].value;
        return fresh;
    }
};
```

Both samples passed 3,000,000-message two-thread tests with ThreadSanitizer, AddressSanitizer and UBSan (GCC 15.2, Clang 21, x86-64). The triple buffer follows the design of the [triple-buffer](https://github.com/HadrienG2/triple-buffer) library.

## 5. Timing and measurement

Write code whose execution time does not depend on its input, then measure it the way it will fail: cold, under interference, with adversarial data, reporting the maximum.

### Predictable execution

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| T-01 | Optional | Where a profile shows mispredictions on a data-dependent branch, compute both sides and select (ternary that compiles to cmov/csel, arithmetic mask). Confirm in the assembly that the compiler kept it branchless. Do not hand-roll tricks preemptively, and never replace if/else with a table of function pointers. | A mispredict costs about 10–25 cycles. Lemire measured a random branch making a loop about 5x slower. Compilers choose cmov by heuristics, GCC and Clang differ, and an indirect-call table blocks inlining. | RT+ | [Pikus, Branchless, CppCon 2021](https://www.youtube.com/watch?v=g-WPhYREFjk); [Slotin, Branchless](https://en.algorithmica.org/hpc/pipelining/branchless/); [Lemire](https://lemire.me/blog/2019/10/15/mispredicted-branches-can-multiply-your-running-times/) |
| T-02 | Should | Give loops a fixed iteration count derived from the configured maximum, known at compile time where possible. | A fixed trip count removes loop-exit mispredictions and vector epilogue loops, so the code path is single and analysable. MISRA and JSF require loop bounds anyway. | RT+ | [Slotin, Binary Search](https://en.algorithmica.org/hpc/data-structures/binary-search/); [LLVM Auto-Vectorization](https://llvm.org/docs/Vectorizers.html) |
| T-03 | Optional | Remove alias ambiguity in hot loops: copy globals and members into locals first, keep opaque function calls out of loop bodies, and use distinct buffers. | For possibly aliasing pointers the compiler emits both a vector and a scalar loop, picked by a runtime overlap check. Two paths with different timing double the WCET analysis effort. | RT+ | [Bogosavljević, loop optimizations](https://johnnysswlab.com/loop-optimizations-taking-matters-into-your-hands/); [LLVM Auto-Vectorization](https://llvm.org/docs/Vectorizers.html) |
| T-04 | Optional | Move error handling and diagnostics out of hot functions into separate non-inlined functions, fold the hot-path checks into one flag test, and keep the hot code footprint small. Include those cold paths in the WCET analysis. | A compact hot path stays in the instruction cache. \[\[likely\]\] and \[\[unlikely\]\] (C++20) only change layout and save about one cycle. The cold path still runs in the worst case. | RT+ | [Gross, CppCon 2024](https://www.youtube.com/watch?v=sX2nF1fW7kI); [Bakhvalov 11-5](https://github.com/dendibakh/perf-book); [Turner, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Cook, CppCon 2017 slides](https://www.smallake.kr/wp-content/uploads/2023/04/When-a-Microsecond-Is-an-Eternity-Carl-Cook-CppCon-2017.pdf) |
| T-05 | Should | For rarely run but time-critical paths (fault reactions, mode switches), either warm their code and data periodically without side effects, for example with a dry run on idle cycles, or budget their full cold-cache cost in the WCET. | Rare code is evicted from the caches and pays full miss penalties exactly when it is needed. | RT+ | [Bakhvalov 12-4](https://github.com/dendibakh/perf-book); [Cook slides](https://www.smallake.kr/wp-content/uploads/2023/04/When-a-Microsecond-Is-an-Eternity-Carl-Cook-CppCon-2017.pdf) |
| T-06 | Should | Fix the CPU frequency on RT targets: no turbo, a fixed governor, deep C-states disabled. Control vector width so the compiler does not emit heavy AVX-512 by accident. | Frequency scaling made two identical runs differ by about 200 ms in Bakhvalov's example. Sleep states add wake-up latency, and wide SIMD downclocks some cores. | RT+ | [Bakhvalov 2-1, 12-4, 12-6](https://github.com/dendibakh/perf-book); [Fog §17.1](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| T-07 | Should | Keep interrupt service routines minimal: capture data into a static buffer and return. Do the processing in a task at lower priority. | Interrupt code preempts everything else, so its length adds to every task's response time. | RT+ | [Fog ch. 18, §15.13](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| T-08 | If used | On GPUs, assume a running kernel cannot be preempted and size each kernel to fit the deadline budget of everything sharing the device. Keep data resident on the device, overlap copies with compute, sync only at fixed points, and avoid warp divergence on data-dependent conditions. | A long low-priority kernel blocks a high-priority one, like priority inversion. Divergent paths within a warp run one after another, so kernel time depends on the input. | RT+ | [oneAPI GPU guide, Kernel Launch](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2025-2/kernel-launch.html); [CUDA Best Practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/) |

### Measuring timing

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| T-09 | Must | Measure under worst-case conditions as well as warm steady state: the longest input path, cold caches where there are any, full load from the other cores, DMA and interrupts, input data the branch predictor cannot memorise, and the first run after a mode switch. Report cold and warm results separately. | Warm, repeated microbenchmarks hide the cache misses and mispredictions that dominate the first or rarest cycle. Fog explicitly recommends worst-case testing where deadlines must be met. | RT+ | [Fog §17.3](https://www.agner.org/optimize/optimizing_cpp.pdf); [Kennelly, How to microbenchmark](https://abseil.io/fast/75); [Ostrovsky](https://igoro.com/archive/gallery-of-processor-cache-effects/) |
| T-10 | Optional | Measure latency with dependency-chained iterations (each output feeds the next input), not repeated independent calls. | Independent calls overlap in the CPU and report throughput, which understates the per-call latency a control loop sees. | RT+ | [Kennelly](https://abseil.io/fast/75); [Bakhvalov 2-6](https://github.com/dendibakh/perf-book) |
| T-12 | Should | Control and record the measurement environment: core pinned and isolated, fixed frequency, SMT off, interrupts steered away, ASLR off. Then repeat the test under realistic worst-case interference. | Noise hides real effects, and even link order or environment size shifts memory layout. Berger's Stabilizer work found -O3 vs -O2 indistinguishable from noise once layout was randomised. | RT+ | [Google Benchmark, reducing variance](https://github.com/google/benchmark); [Bakhvalov, Appendix A](https://github.com/dendibakh/perf-book); [Berger, CppCon 2020](https://www.youtube.com/watch?v=koTf7u0v41o) |
| T-13 | Should | Time short sections with the cycle counter: rdtsc on x86, fenced as lfence;rdtsc … rdtscp;lfence, PMCCNTR\_EL0 on 64-bit ARM once the kernel allows access, DWT CYCCNT on Cortex-M. CNTVCT\_EL0 is a slower fixed-rate timer, not a cycle counter. Use a monotonic clock for longer sections. Characterise the timer's resolution and cost first, and run enough iterations to be far above its resolution. | Reading the counter costs about 5–12 ns. clock\_gettime costs about 20 ns when the kernel serves it in user space (vDSO) and several hundred ns when it falls back to a system call; we measured 19 and 677 ns on x86-64 under WSL 2. An unfenced rdtsc can be reordered and shrink the interval. Windows timers proved unreliable below about 1 ms. | RT+ | [Bakhvalov 2-5](https://github.com/dendibakh/perf-book); [Godbolt, C++Now 2026](https://hudson-trading.github.io/its-about-time); [C++ timing in Windows](https://baremetalcode.blogspot.com/2011/10/c-timing-strategies-compared-in-windows.html) |
| T-14 | Should | Stop the optimiser from deleting or moving measured work (DoNotOptimize, ClobberMemory). Treat impossibly fast results as bugs and sanity-check them against hardware limits. | Compilers remove unused results, which makes measurements meaningless. | RT+ | [Kennelly](https://abseil.io/fast/75); [Google Benchmark](https://github.com/google/benchmark) |
| T-15 | Should | Do not use unit-test durations or isolated microbenchmarks as timing evidence. Re-measure inside the integrated control loop with realistic data. | A unit test fits in cache, so code that is fast in isolation (heavily unrolled, say) can be slower in the full system. | RT+ | [Fog §17.2](https://www.agner.org/optimize/optimizing_cpp.pdf); [Bakhvalov 2-4](https://github.com/dendibakh/perf-book) |
| T-16 | Should | Run timing benchmarks continuously in CI on fixed target hardware. Compare against a baseline with a ratio and a significance test, and fail the build on regression. | Timing regressions return silently. Celero reports results relative to a baseline with bootstrap confidence intervals. | RT+ | [Celero](https://github.com/DigitalInBlue/Celero); [Adelstein-Lelbach, CppCon 2015](https://github.com/CppCon/CppCon2015) |
| T-17 | Should | Measure WCET with library hardening and assertions enabled exactly as shipped. Keep every condition that is checked in production O(1). | Each hardened access adds a compare-and-branch. A full-collection predicate can blow the budget. | RT+ | [Filipek, C++26 hardening](https://www.cppstories.com/2026/hardening-experiments/); [Filipek, contracts](https://www.cppstories.com/2026/cpp26_contracts/) |
| T-18 | Should | Keep always-on timing probes in production: a scoped probe writes a timestamp into a pre-allocated buffer, and a non-RT thread aggregates and ships the data. Bound and measure the probe cost, and never do I/O on the RT thread. For anything beyond that, prefer probes you can switch on at runtime, such as Clang XRay. | Integrated behaviour differs from isolated benchmarks. Tracy measures about 2.25 ns per zone because the target only records an event. An XRay probe that is switched off costs a few NOPs, so the flight build and the instrumented build stay the same binary. | RT+ | [Gross, CppCon 2024](https://www.youtube.com/watch?v=sX2nF1fW7kI); [Gross slides](https://github.com/CppCon/CppCon2024/blob/main/Presentations/When_Nanoseconds_Matter.pdf); [Hauser, CTRACK, CppCon 2025](https://www.youtube.com/watch?v=en4OQvZePqg); [Tracy](https://github.com/wolfpld/tracy) |

## 6. Language features

Use the subset of C++ whose run-time cost is fixed and visible: no exceptions or RTTI on RT paths, static dispatch where the type is known at build time, compile-time computation, and no undefined behaviour used as an optimisation.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| L-01 | Must | Build RT code without exceptions, mark RT functions noexcept, and report errors through \[\[nodiscard\]\] status codes or a result type (AR-16). If exceptions stay anywhere in the RT partition, the WCET analysis must cover the throw paths. | Unwinding time is hard to bound and a throw costs thousands of cycles. Fog notes the cost that matters each cycle is checking for errors, not handling them. The Core Guidelines (I.10) argue against banning exceptions for speed; for hard RT, determinism decides. | RT+ | [Fog §8.1–8.2, §9.5](https://www.agner.org/optimize/optimizing_cpp.pdf); [Stone, C++Now 2016](https://cppnow2016.sched.com/event/6SYt/exceptional-performance); [C++ Best Practices](https://github.com/cpp-best-practices/cppbestpractices/blob/master/08-Considering_Performance.md); AUTOSAR A15-0-6 to A15-0-8 |
| L-02 | Should | Check preconditions and invariants with one project assert macro that stays on in release builds and calls the fault handler (S-16). Use it often: on average two checks per function, or at least one in every function over 10 lines. Keep its conditions free of side effects. Use it for programming errors only: bad input, sensor faults and failed hardware reads go through the error-handling path. Do not use C++26 contracts in product code yet. | Frequent checks catch an impossible state close to its cause. A check that is compiled out, or that only logs, still runs into the undefined behaviour it was meant to stop. C++26 is not published: its October 2026 ballot failed, mostly over contracts, and GCC 16 is the only released compiler that lists them, as an experiment. | RT+ | [Filipek, C++26 contracts](https://www.cppstories.com/2026/cpp26_contracts/); [P4476R0](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2026/p4476r0.pdf); [GCC C++ status](https://gcc.gnu.org/projects/cxx-status.html); Power of 10 R5; JPL R16; F´ code style |
| L-03 | Should | Turn off RTTI (-fno-rtti). Do not use dynamic\_cast or typeid. | RTTI adds data to every polymorphic class, and dynamic\_cast is a run-time search slower than a virtual call. | RT+ | [Fog §7.23](https://www.agner.org/optimize/optimizing_cpp.pdf); [Wikibooks, run-time support](https://en.wikibooks.org/wiki/Optimizing_C%2B%2B/Code_optimization/Run-time_support) |
| L-04 | Optional | Use static dispatch (templates, CRTP, std::variant over a closed set) when the type is fixed per build or configuration, and avoid virtual calls over mixed-type sequences in inner loops. Do not ban virtual functions elsewhere without measurement. | A predicted virtual call costs a few cycles and a mispredicted one about 15–20, and it blocks inlining. Shemesh found measured differences flipped between CPUs, compilers and flags. | RT+ | [Fog §7.22, §9.3](https://www.agner.org/optimize/optimizing_cpp.pdf); [Slotin, Indirect Branching](https://en.algorithmica.org/hpc/architecture/indirect/); [Shemesh, CppCon 2023](https://www.youtube.com/watch?v=i5MAXAxp_Tw) |
| L-05 | Should | Avoid multiple and virtual inheritance in RT classes. Prefer composition. | They complicate dispatch and member access, and make object layout harder to analyse. | RT+ | [Fog §7.8, §7.24](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| L-06 | Should | Compute at compile time with constexpr (or consteval, C++20), and check sizes, layout and platform assumptions with static\_assert. Generate lookup tables at build time, never at runtime. Initialise state fully at construction, and do not compute derived values lazily in the first cycle. | Compile-time values and checks cost no time and cannot be skipped. Lazy init puts the cost on the first cycle and adds a hidden branch to every call. Large tables can still miss cache, so measure. | RT+ | [Core Guidelines Per.11](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rper-Comp); [Slotin, Precomputation](https://en.algorithmica.org/hpc/compilation/precalc/); [Turner, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Fog §7.1](https://www.agner.org/optimize/optimizing_cpp.pdf); JPL R16; AUTOSAR A7-1-1 |
| L-07 | Should | Use lambdas instead of std::bind. Replace std::function with a template parameter, a fixed-buffer callable (SG14 inplace\_function) that fails to compile when the capture is too large, or a non-owning function\_ref (planned for C++26) when the callee does not store it. | std::function was measured calling operator new for a 24-byte capture. function\_ref owns nothing, so a stored one can dangle. Turner measured std::bind at about 1.9x a direct call. AUTOSAR A18-9-1 bans std::bind. | RT+ | [Turner, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [C++ Best Practices](https://github.com/cpp-best-practices/cppbestpractices/blob/master/08-Considering_Performance.md); [Cook slides](https://www.smallake.kr/wp-content/uploads/2023/04/When-a-Microsecond-Is-an-Eternity-Carl-Cook-CppCon-2017.pdf) |
| L-08 | Must | Ban implicit conversions between integer, character, enum and floating types: no narrowing, and no mixed signed and unsigned arithmetic or comparison. Use \<cstdint> fixed-width types, explicit constructors and a checked narrowing cast, and avoid default arguments in public APIs. | These conversions are a common source of silent errors in control maths. Muła shows a char silently binding to an int parameter whose default filled the gap. -Wconversion and -Wsign-conversion report them at compile time. | RT+ | [Muła, implicit conversion](http://0x80.pl/notesen/2015-11-28-implicit-conversion.html); [Fog §7.2](https://www.agner.org/optimize/optimizing_cpp.pdf); AUTOSAR A3-9-1, A4-7-1; MISRA C++:2023 7.0.5, 7.0.6; Core Guidelines ES.46, ES.100 |
| L-09 | Should | Reinterpret bytes only through one reviewed helper: std::memcpy inside it in C++17, std::bit\_cast in C++20. Never use unions or reinterpret\_cast for type punning. Under MISRA C++:2023 the memcpy needs one deviation record. | The other forms are undefined behaviour or alignment hazards. memcpy of a small fixed size compiles to a register move. MISRA rule 24.5.2 (required) bans memcpy, memmove and memcmp. | RT+ | [Doumler, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Muła, SWAR parsing](http://0x80.pl/notesen/2014-10-12-parsing-decimal-numbers-part-1-swar.html); [CodeQL coding-standards rule list](https://github.com/github/codeql-coding-standards/blob/main/rules.csv) |
| L-10 | Should | Never use undefined behaviour as an optimisation tool: no \_\_builtin\_unreachable, \_\_builtin\_assume, restrict or #pragma ivdep without a documented deviation and an assertion that checks the assumption in test builds. | If the assumption is false the program is undefined or silently wrong. Pikus recommends narrow contracts for speed; keep them, but make violations detectable. | RT− if used | [Slotin, Contract Programming](https://en.algorithmica.org/hpc/compilation/contracts/); [Pikus, Design for Performance, CppCon 2018](https://www.youtube.com/watch?v=m25p3EtBua4) |
| L-11 | Optional | Keep implicit moves: follow the rule of zero, or default the move operations if you declare a destructor or copy. Return by value and never write return std::move(local). | A user-declared destructor silently turns moves into copies. An explicit move blocks return-value optimisation. | TP | [Talbot, CppCon 2018](https://www.youtube.com/watch?v=EovBkh9wDnM); [C++ Best Practices](https://github.com/cpp-best-practices/cppbestpractices/blob/master/08-Considering_Performance.md) |
| L-12 | Optional | Keep parameters of hot functions small and trivially copyable so they travel in registers. Pass larger objects by const reference. | Oversized or non-trivial parameters spill to the stack. | TP | [Bacherikov, CppCon 2023](https://www.youtube.com/watch?v=9fRnSQkpNGg) |
| L-13 | Optional | Prefer named algorithms to hand-written loops, but only those that do not allocate (std::stable\_sort and std::inplace\_merge may allocate). Prefer library components that build without exceptions and allocate nothing, such as fast\_float. | Named algorithms have explicit bounds and are easier to review. A library call that allocates or throws breaks M-01 and L-01. | RT+ | [Parent, C++ Seasoning](https://sean-parent.stlab.cc/presentations/2013-09-11-cpp-seasoning/cpp-seasoning.pdf); [fast\_float](https://github.com/fastfloat/fast_float); [simdjson](https://github.com/simdjson/simdjson) |
| L-14 | Optional | Do not combine templates with polymorphic classes, and move code that does not depend on template parameters into non-template functions. | Each instantiation duplicates vtables and code, growing the instruction-cache footprint and the amount of code to verify. | TP | [Wikibooks, Performance-worsening features](https://en.wikibooks.org/wiki/Optimizing_C%2B%2B/Writing_efficient_code/Performance_worsening_features) |
| L-15 | If used | Keep secret-dependent code (crypto in secure-communication modules) constant-time, and verify it with tools such as dudect or ct-verif rather than by inspection. | The compiler can reintroduce branches. Constant-time code also has flat timing, which helps WCET. | RT+ | [UltrafastSecp256k1](https://github.com/shrec/UltrafastSecp256k1) |

```cpp
// Static dispatch when the sensor type is fixed per build
template <class Sensor>
class Channel {
    Sensor s_;
public:
    [[nodiscard]] Status sample(Reading& out) noexcept {
        return s_.read(out);
    }
};
```

## 7. Numerics

Fix the floating-point contract (denormal policy, rounding, contraction, evaluation order) as a system-level decision, keep it identical across model, simulation and target, and handle NaN, overflow and division by zero explicitly.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| N-01 | Should | Treat subnormal (denormal) floats as a timing hazard. Decide the flush-to-zero / denormals-are-zero policy at system level, set it once per thread at start-up, and document it as a numerical deviation. Do not change the FP control register or the rounding mode inside RT loops, and check in each cycle that no library has changed them. | Denormal operands cost up to about 175x on Core 2 and about 140 extra cycles per SSE multiply on Sandy Bridge, so time depends on data. FTZ breaks gradual underflow: a ≠ b no longer guarantees a − b ≠ 0. Writing the control register flushes the pipeline, and third-party code that changes rounding or denormal mode silently changes results. | RT+ | [Dawson, That's Not Normal](https://randomascii.wordpress.com/2012/05/20/thats-not-normalthe-performance-of-odd-floats/); [Fog §7.3, §7.32, §8.4](https://www.agner.org/optimize/optimizing_cpp.pdf); [Bakhvalov 12-2](https://github.com/dendibakh/perf-book); [Dawson, FP determinism](https://randomascii.wordpress.com/2013/07/16/floating-point-determinism/) |
| N-02 | Should | Snap state variables that decay toward zero (filter states, integrators, residual velocities) to exactly 0 below a defined threshold. | This removes the cause of denormals without a global switch and keeps timing independent of the data. | RT+ | [Dawson](https://randomascii.wordpress.com/2012/05/20/thats-not-normalthe-performance-of-odd-floats/) |
| N-03 | Should | Keep one floating-point contract across host simulation, HIL and target: same contraction (FMA) setting, same denormal policy, same reduction order, same math library assumptions. Re-baseline reference results whenever the toolchain changes. | Results change with vector width, thread count, flags and architecture, which breaks back-to-back testing against the model. Drakeford argues reproducibility can be had at near full speed. | RT+ | [Dawson, FP determinism](https://randomascii.wordpress.com/2013/07/16/floating-point-determinism/); [Drakeford, CppCon 2026](https://www.youtube.com/watch?v=-5yzXMyyV98) |
| N-05 | Must | Range-check floating values before converting them to integers, and write comparisons so that NaN falls into a defined safe branch. | Out-of-range float-to-int conversion is undefined behaviour (often INT\_MIN). Every comparison with NaN except != is false, so NaN lands silently in the else branch. | RT+ | [Fog §8.3](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| N-06 | Should | Let NaN and Inf propagate and check once with std::isfinite at module outputs or boundaries, then substitute a safe value. Do not rely on FP traps or errno. Never use NaN as a filler or "uninitialised" marker; use zero plus a validity flag. | Propagation is free; traps are slow and unsuitable for control loops. x87 NaN operations were 370–900x slower. Some operations do not propagate (x/Inf = 0). | RT+ | [Slotin, IEEE 754](https://en.algorithmica.org/hpc/arithmetic/ieee-754/); [Fog §8.3–8.4](https://www.agner.org/optimize/optimizing_cpp.pdf); [Dawson](https://randomascii.wordpress.com/2012/05/20/thats-not-normalthe-performance-of-odd-floats/) |
| N-07 | Must | Prevent signed integer overflow by choosing widths so it cannot occur, and keep shift counts below the operand’s width. Where overflow can occur, check with \_\_builtin\_add\_overflow (GCC, Clang) or one reviewed checked-arithmetic helper. Use unsigned types only where wraparound is intended. | Signed overflow is undefined behaviour and the compiler may delete a hand-written check such as a + b < a. | RT+ | [Fog §8.5](https://www.agner.org/optimize/optimizing_cpp.pdf); [Slotin, Integer Numbers](https://en.algorithmica.org/hpc/arithmetic/integer/); CERT INT30-C to INT34-C; Core Guidelines ES.103 to ES.105 |
| N-08 | Must | Check the divisor before every division. For integers, exclude zero and the pair INT\_MIN / −1. For floating point, require a magnitude above a stated minimum, written so that NaN fails: if (!(std::fabs(d) > kMin)), use the safe value. Comparing with 0.0F alone is not enough. | Integer division by zero traps on x86 and usually kills the process; other targets silently return 0 or −1. In our test, INT\_MIN / −1 killed the process too, and a divisor of 1e-37F passed a check against zero and gave infinity. In Honda’s 2026 recall of 635,808 vehicles, a floating-point division by zero could switch power steering assist off. | RT+ | [Fog §8.5](https://www.agner.org/optimize/optimizing_cpp.pdf); [Honda recall 26V-721](https://static.nhtsa.gov/odi/rcl/2026/RCLRPT-26V721-7592.pdf) |
| N-09 | Optional | Make divisors compile-time constants (ideally powers of two) and turn repeated FP division into multiplication by a precomputed reciprocal. Let the compiler generate constant-division code. | Integer division takes about 10–80 cycles and on some cores its latency depends on the operand values. A multiply-and-shift has fixed cost. | RT+ | [Slotin, Integer Division](https://en.algorithmica.org/hpc/arithmetic/division/); [Fog §7.2, §15.5](https://www.agner.org/optimize/optimizing_cpp.pdf); [Alexandrescu, three tips](https://engineering.fb.com/2013/03/15/developer-tools/three-optimization-tips-for-c/) |
| N-10 | Should | Choose float or double per signal path deliberately. Do not mix them in one expression; give float literals the f suffix. Minimise int/float conversions in inner loops. | Each precision conversion costs cycles; Fog reports up to 5x speedups from removing them. Mixed precision is also a classic source of unintended rounding. | TP | [Fog §7.11, §15.7](https://www.agner.org/optimize/optimizing_cpp.pdf); [C++ Best Practices](https://github.com/cpp-best-practices/cppbestpractices/blob/master/08-Considering_Performance.md) |
| N-11 | Should | Bound accumulated rounding error in long-running integrators and sums: use a wider accumulator, compensated (Kahan) summation or periodic re-normalisation, and rewrite cancellation-prone expressions. | A float counter stops advancing at 2^24. Absolute error grows with uptime. | RT+ | [Slotin, Rounding Errors](https://en.algorithmica.org/hpc/arithmetic/errors/) |
| N-12 | If used | Compare results across CPU and GPU, or serial and parallel code, only with defined tolerances. In safety-relevant reductions, fix the reduction order; do not accumulate floats with atomics. | Floating-point addition is not associative, so parallel reordering, FMA and device differences change bits. Compiler fusion's determinism varies. | RT+ | [CUDA Best Practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/); [NVIDIA, kernel fusion](https://developer.nvidia.com/blog/?p=119743); [oneTBB](https://github.com/uxlfoundation/oneTBB) |
| N-13 | Should | Parse and format numbers only with std::from\_chars/std::to\_chars (or fast\_float), checking both the error code and the end pointer. Do not use atoi, stoi, atof or stringstream. Keep text parsing out of periodic tasks. | from\_chars never throws, allocates or reads the locale, and measured 2–4.5x faster than stoi and about 50x faster than istringstream. Fast float parsers have a rare slow fallback (about 0.2% of inputs). | RT+ | [Filipek, from\_chars](https://www.cppstories.com/2018/12/fromchars/); [Lemire, arXiv 2101.11408](https://arxiv.org/abs/2101.11408); [fast\_float](https://github.com/fastfloat/fast_float); AUTOSAR A18-0-2 |
| N-14 | Should | Do not let results depend on hidden global state such as rounding mode or locale, and do not use a hash or algorithm whose output differs by compiler, platform or endianness for any persisted, transmitted or compared value. | FarmHash and mum-hash gave different results across compilers and platforms in Pranckevičius's tests. | RT+ | [Pranckevičius, more hash tests](https://aras-p.info/blog/2016/08/09/More-Hash-Function-Tests/); [fast\_float](https://github.com/fastfloat/fast_float) |
| N-15 | Should | Never use rand(). Use a \<random> engine with an explicit documented seed, or a project-owned PRNG with fixed algorithm and seed where results must match across platforms. | rand() has hidden global state and an unspecified range, and modulo skews it. Standard distributions are not bit-identical across library implementations. | RT+ | [Lavavej, rand() Considered Harmful](https://www.youtube.com/watch?v=LDPMpc-ENqY) |
| N-16 | Should | On a processor without an FPU, prefer fixed-point types from a library, and choose the overflow behaviour on purpose: wrapping only where overflow is proven impossible, a trapping or saturating type where it is credible, a widening type where the range grows. One floating-point literal can pull in the whole software-float library. On a single-precision FPU, use float, not double. | Software floating point is large and slow, and its timing varies with operand values. Plain scaled integers wrap silently; constexpr evaluation also rejects overflow at compile time. | RT+ | [Fog ch. 18](https://www.agner.org/optimize/optimizing_cpp.pdf); [CNL](https://johnmcfarlane.github.io/cnl/) |

```cpp
void rt_thread_init() noexcept {            // call once in every RT thread
#if defined(__x86_64__)
    _mm_setcsr(_mm_getcsr() | 0x8040);      // FTZ + DAZ
#elif defined(__aarch64__)
    // Inline assembly needs a MISRA permit (P-13).
    std::uint64_t fpcr = 0;
    __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr));
    fpcr |= std::uint64_t{1} << 24;         // FZ
    __asm__ volatile("msr fpcr, %0" : : "r"(fpcr));
#else
#error "Set the denormal policy for this target (N-01)"
#endif
}
inline float decay(float s) noexcept {
    s *= kDecay;
    return std::fabs(s) < kSnapEps ? 0.0f : s;   // never becomes subnormal
}
```

## 8. Compiler and build

Treat the compiler and every flag as a frozen, qualified configuration item. The binary you test must be the binary you ship, reproducible bit for bit, with no profile-dependent, runtime-dispatched or just-in-time code.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| B-01 | Must | Freeze the compiler version, language version (-std=c++17), optimisation level, target ISA (-march/-mtune or explicit feature flags) and every code-generation flag as configuration items, identical for test and flight builds. Never build your own code with -march=native or function multiversioning. If a library picks its code by processor at runtime, as glibc does, record the processor model too. Make code free of undefined behaviour before raising the -O level, and test at the shipping level. | -O levels change size and speed in different directions across compilers, and code that relies on undefined behaviour breaks at higher levels. -march=native ties the binary to the build machine. A build without -std= changes language on a compiler upgrade: GCC 16 moved its default to C++20. | RT+ | [Haines, Compiler Switches, CppCon 2016](https://github.com/CppCon/CppCon2016); [Slotin, Flags and Targets](https://en.algorithmica.org/hpc/compilation/flags/); [GCC 16 changes](https://gcc.gnu.org/gcc-16/changes.html) |
| B-02 | Must | Ban the fast-math family in safety code: -ffast-math, -Ofast, -ffinite-math-only, -fassociative-math, -freciprocal-math, -fno-signed-zeros, CUDA -use\_fast\_math. On Intel icx/icpx set -fp-model=precise explicitly, because fast is the default at -O2. Set -ffp-contract explicitly. | These flags reorder operations, assume NaN and Inf never occur (deleting your NaN checks), and change results by toolchain and target. | RT+ | [Haines](https://github.com/CppCon/CppCon2016); [oneAPI GPU guide, FP trade-offs](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2025-2/accuracy-versus-performance-tradeoffs-in-floating.html); [Fog §8.3, §9.5](https://www.agner.org/optimize/optimizing_cpp.pdf); [LLVM Auto-Vectorization](https://llvm.org/docs/Vectorizers.html) |
| B-03 | If used | On x86 targets, never compile for the x87 FPU (-mfpmath=sse -msse2 or higher), and pin the floating-point ABI. | x87 is very slow on special values, and its 80-bit precision makes results differ from SSE and GPU code. | RT+ | [Dawson](https://randomascii.wordpress.com/2012/05/20/thats-not-normalthe-performance-of-odd-floats/); [CUDA Best Practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/) |
| B-04 | Should | Do not use profile-guided optimisation in certified builds. If a program must, use instrumentation profiles (not sampling), keep the merged .profdata under configuration control, build with -Werror=profile-instr-out-of-date, and re-verify timing after every re-profile. | PGO changes layout and inlining from profile data, so the same source gives different object code, and paths cold during profiling (often fault paths) may get worse WCET. | RT− | [Clang PGO](https://clang.llvm.org/docs/UsersManual.html#profile-guided-optimization); [Strobelight](https://engineering.fb.com/2025/01/21/production-engineering/strobelight-a-profiling-service-built-on-open-source-technology/) |
| B-05 | If used | If you use LTO/ThinLTO, freeze it as a qualified configuration: pinned linker and plugin, fixed thread settings, cache disabled for release builds. Rebuild every release from clean sources and check the binary is bit-identical. | Link-time inlining weakens per-file traceability of object code, and caches and parallel back ends can introduce hidden variation. | RT+ | [Clang ThinLTO](https://clang.llvm.org/docs/ThinLTO.html); [C++ Best Practices](https://github.com/cpp-best-practices/cppbestpractices/blob/master/08-Considering_Performance.md) |
| B-06 | Should | Never ship instrumented binaries (profile-generate, coverage) or code that calls profiling runtime hooks. | Instrumentation adds counters and overhead, and profile-control macros can change control flow. | RT+ | [Clang PGO](https://clang.llvm.org/docs/UsersManual.html#profile-guided-optimization) |
| B-07 | Should | In RT builds, turn off exceptions (-fno-exceptions), enable -ffunction-sections with --gc-sections, and give file-local functions internal linkage. | This yields a smaller image and removes dead code that would otherwise have to be verified. On x86-64, GCC still emits unwind tables unless you add -fno-asynchronous-unwind-tables (checked with GCC 15.2). | RT+ | [Fog §9.5, ch. 19](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| B-08 | Must | Enable standard-library hardening in every configuration, including release: -D\_LIBCPP\_HARDENING\_MODE=\_LIBCPP\_HARDENING\_MODE\_FAST for libc++, -D\_GLIBCXX\_ASSERTIONS for libstdc++, /D\_MSVC\_STL\_HARDENING=1 for MSVC. Measure the WCET with it on. If your frozen library has no such mode, use containers that check their own bounds. | Out-of-bounds indexing and empty-optional access become a defined stop instead of undefined behaviour. The check ends the process, so connect it to the fault handler (S-16). None of the three libraries turns this on by default in an optimised build. Google measured an average cost of 0.30% in its server code and found over 1,000 bugs; it gives no worst-case figure. | RT+ | [libc++ hardening](https://libcxx.llvm.org/Hardening.html); [libstdc++ macros](https://gcc.gnu.org/onlinedocs/libstdc++/manual/using_macros.html); [Google: hardened libc++](https://security.googleblog.com/2024/11/retrofitting-spatial-safety-to-hundreds.html?m=1) |
| B-09 | Optional | Generate and archive optimisation remarks (-Rpass-missed=loop-vectorize, -fsave-optimization-record -gcolumn-info) for critical modules. | Compilers do not warn about missed or applied optimisations. Remarks record which loops were vectorised, which supports object-code review. | RT+ | [LLVM Auto-Vectorization](https://llvm.org/docs/Vectorizers.html) |
| B-10 | Optional | Get SIMD speed first from loops the auto-vectoriser handles (fixed trip count, aligned buffers, no aliasing), then from portable SIMD types (Highway, or std::simd in C++26), and only last from intrinsics. Handle loop remainders explicitly with a scalar tail or masked lanes. | Intrinsics are platform-specific and hard to verify. One SIMD instruction is not one time step: SIMD division was 2–4x slower per instruction than scalar on some CPUs. | TP | [Doumler, C++Now 2016](https://github.com/boostcon/cppnow_presentations_2016); [Krzikalla, CppCon 2024](https://www.youtube.com/watch?v=r7T6JifMBkU); [Steagall, CppCon 2020](https://www.youtube.com/watch?v=qejTqnxQRcw) |
| B-11 | Should | Do not force vectorisation with pragmas (#pragma omp simd, clang loop vectorize(enable), ivdep) to override the compiler's dependence analysis. | When vectorisation fails there is a reason: a dependence, aliasing or IEEE semantics. Forcing it can produce wrong results. | RT− if used | [Bogosavljević](https://johnnysswlab.com/loop-optimizations-taking-matters-into-your-hands/); [LLVM Auto-Vectorization](https://llvm.org/docs/Vectorizers.html) |
| B-12 | If used | Select the SIMD instruction set statically at build time (Highway HWY\_STATIC\_DISPATCH, simdjson SIMDJSON\_IMPLEMENTATION\_X=0). | Runtime dispatch creates several code paths that all need coverage and WCET analysis, and its first call carries a one-off detection cost. | RT+ | [Highway](https://github.com/google/highway); [simdjson implementation selection](https://github.com/simdjson/simdjson) |
| B-13 | Optional | Do not hand-unroll loops or apply compiler-specific micro-tuning unless the gain is measured with the qualified compiler version. | Gains are often small (about 20%) and do not carry across compilers, versions or CPUs. | TP | [Bogosavljević](https://johnnysswlab.com/loop-optimizations-taking-matters-into-your-hands/) |
| B-14 | Should | Ban JIT compilation and self-modifying code. Compile GPU kernels ahead of time for the exact deployed device (cubin/SASS, oneAPI spir64\_gen). | JIT adds a large first-launch latency, and the code that runs is not the code you verified. | RT+ | [Bastien, JIT, CppCon 2020](https://www.youtube.com/watch?v=tWvaSkgVPpA); [oneAPI AOT](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2025-2/ahead-of-time-compilation.html); [CUDA Best Practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/) |
| B-15 | Optional | Benchmark algorithms designed for 64-bit machines on the actual target word size and ISA before using them on 32-bit MCUs. | xxHash64 fell from about 13 GB/s to about 1 GB/s on a 32-bit build, and rankings changed between Intel, AMD and ARM. | TP | [Pranckevičius, more hash tests](https://aras-p.info/blog/2016/08/09/More-Hash-Function-Tests/) |
| B-16 | If used | With dynamic linking on Linux, link every program and library with -z relro -z now, use the initial-exec TLS model, load all libraries before the RT phase, and never call dlopen or dlclose in it. | With lazy binding, the first call to a library function looks up its symbol and may allocate memory. A library loaded at run time allocates its thread-local data on first use. The glibc manual advises against both. | RT+ | [glibc: dynamic linker hardening](https://sourceware.org/glibc/manual/latest/html_node/Dynamic-Linker-Hardening.html) |
| B-17 | Should | Build with the OpenSSF hardening flags, listed one by one in the frozen build: -fstack-protector-strong, -fstack-clash-protection, -D\_FORTIFY\_SOURCE=3, -ftrivial-auto-var-init=zero. Measure the WCET with them on. | They turn stack corruption into a defined stop and an uninitialised read into a zero. Do not rely on the shortcut -fhardened: its contents may change between GCC releases, and GCC for bare-metal Arm drops all of it with only a warning. | QA | [OpenSSF compiler hardening guide](https://raw.githubusercontent.com/ossf/wg-best-practices-os-developers/main/docs/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C%2B%2B.md); [Topi, CppCon 2026](https://raw.githubusercontent.com/CppCon/CppCon2026/main/Presentations/Memory_Safety_on_a_Microcontroller.pdf) |
| B-18 | Should | At every release, read your compiler’s list of known problems and your processor’s errata sheet, and record which entries apply to your code. | Some wrong-code bugs are found only after you have frozen the compiler. The qualified Ferrocene toolchain tracks its known problems for exactly this purpose. Some processor faults need a build option too: GCC has two for errata of the Cortex-A53. | QA | [Ferrocene: known problems](https://public-docs.ferrocene.dev/main/qualification/plan/kp-tracking.html); [GCC: AArch64 options](https://gcc.gnu.org/onlinedocs/gcc/AArch64-Options.html) |

```text
# Illustrative RT release build (GCC/Clang, x86-64). Qualify your own set.
-std=c++17 -O2 -march=x86-64-v3 -ffp-contract=off -fno-math-errno
-fno-exceptions -fno-rtti -fno-unwind-tables -fno-asynchronous-unwind-tables
-ffunction-sections -fdata-sections -fstack-usage
-Wl,--gc-sections -Wl,-z,relro,-z,now

# Hardening (B-08, B-17). Measure the worst-case time with it on.
-D_GLIBCXX_ASSERTIONS -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3
-fstack-protector-strong -fstack-clash-protection
-ftrivial-auto-var-init=zero

# Warnings, all treated as errors
-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion
-Wdouble-promotion -Wfloat-equal -Wold-style-cast -Wimplicit-fallthrough
-Wswitch-enum -Wvla -Walloca -Wframe-larger-than=4096 -Werror

# Extra check in a GCC build: the stack limit of each function (M-10)
-Wstack-usage=4096

# Extra checks in a Clang build
-Wfunction-effects -Wperf-constraint-implies-noexcept -Wthread-safety
-Wglobal-constructors -Wexit-time-destructors
```

## 9. Tooling

Use profilers to find hotspots, tracers to see individual activations, and dynamic analysers for correctness on the host. None of them computes a WCET bound, so the certification argument rests on WCET analysis and on qualified tools.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| TO-01 | Should | Run heavyweight dynamic analysis (Valgrind, leak checkers, sanitizers) on host or SIL builds in CI, and never take timing data from those runs. | Valgrind's instrumentation overhead is significant and distorts timing. Correctness evidence and timing evidence come from separate runs. | RT+ | [Valgrind](https://valgrind.org/) |
| TO-02 | Optional | Explain timing outliers with hardware counters (cycles, cache misses, mispredicts, page faults, TLB events) and with Intel PT or LBR traces. Treat sampling results as statistical. | Samples land some instructions after the event (skid), and multiplexed counters are scaled estimates with 5–15% overhead. Processor tracing recovers the exact history of a rare glitch. | RT+ | [Linux perf tutorial](https://perfwiki.github.io/main/tutorial/); [Bakhvalov ch. 5–6](https://github.com/dendibakh/perf-book); [PAPI](https://icl.utk.edu/papi/) |
| TO-03 | Optional | For each hot kernel, check generated assembly, stack usage (-fstack-usage) and vectorisation with the target compiler. Use llvm-mca or uiCA for static throughput estimates, and apply uops.info numbers to x86 only. | This catches unexpected calls, spills and stack growth. Static analysers show port pressure but are not cycle-accurate schedules. | RT+ | [Compiler Explorer](https://godbolt.org/); [Slotin, Machine Code Analyzers](https://en.algorithmica.org/hpc/profiling/mca/); [uops.info](https://uops.info/) |
| TO-04 | Optional | Keep frame pointers and debug symbols in profiling builds (-fno-omit-frame-pointer -g), symbolise offline, and record every flag that differs from the flight build. | Cheap stack walking enables low-overhead sampling. A documented flag difference keeps the profiling build traceable to the flight build. | RT+ | [Strobelight](https://engineering.fb.com/2025/01/21/production-engineering/strobelight-a-profiling-service-built-on-open-source-technology/); [Proffy](https://github.com/pauldoo/proffy) |
| TO-05 | Should | Give any on-target tracer a fixed, pre-reserved buffer, make it drop data rather than stall the producer, and ship data off the target through a non-RT channel. Use the high-resolution hardware timer as its timebase. | Without on-demand mode, Tracy can buffer gigabytes that are never released. On ARM its timer register has about 40 ns resolution versus 250 ns–1 µs for the system timer. | RT+ | [Tracy](https://github.com/wolfpld/tracy); [heaptrack](https://github.com/KDE/heaptrack) |
| TO-06 | Optional | Use causal profiling (Coz latency points) during development to find which code actually affects end-to-end latency. | A conventional profiler shows where time is spent, not which speed-ups would shorten the critical path. | QA | [Coz](https://github.com/plasma-umass/coz); [Berger, CppCon 2020](https://www.youtube.com/watch?v=koTf7u0v41o) |
| TO-07 | Should | Do not depend on archived or end-of-life tools for long-lived certified programs, and qualify any tool whose output becomes certification evidence (DO-330, ISO 26262-8 clause 11). | Programs are certified for decades. CodeXL was archived in 2020, Hayai in 2024, and AQTime support ends after June 2026. | RT+ | [CodeXL](https://github.com/GPUOpen-Archive/CodeXL); [Hayai](https://github.com/nickbruun/hayai); [AQTime](https://support.smartbear.com/aqtime/docs/) |
| TO-08 | Must | Prove that every check of the merge gate still fires: keep one planted violation per check and a CI job that expects each finding. Add the other automated checks when you can. Run clang-tidy --verify-config after every tool update. | LLVM 22 took the clang-analyzer checks out of clang-tidy’s defaults, and LLVM 23 removed the whole hicpp module. In our test, clang-tidy 21 ignored an unknown check name silently; only --verify-config reported it. | QA | [clang-tidy 23 release notes](https://releases.llvm.org/23.1.0/tools/clang/tools/extra/docs/ReleaseNotes.html); [clang-tidy 22 release notes](https://releases.llvm.org/22.1.0/tools/clang/tools/extra/docs/ReleaseNotes.html); [opendbc: planted MISRA violations](https://raw.githubusercontent.com/commaai/opendbc/master/opendbc/safety/tests/misra/test_mutation.py) |
| TO-09 | Must | Show for every third-party component why it is good enough for its safety level. There are three ways: verify it like your own code, qualify it as a component (ISO 26262-8 clause 12, or previously developed software in DO-178C), or isolate it in a partition (AR-06) and handle its failures. Review its default settings, and at every release its reported defects. Treat ground tools that produce flight or vehicle data the same way. | The Spirit rover’s project banned heap use after start-up in its own code but not in the bought-in file system that then failed. Mars Pathfinder’s operating system left priority inheritance off by default. NASA asks for the same verification level for reused software. | QA | [Reeves and Neilson: Spirit](https://www.cs.princeton.edu/courses/archive/spr08/cos333/mars.rover.pdf); [NASA SWE-027](https://swehb.nasa.gov/spaces/SWEHBVD/pages/102695410/SWE-027+-+Use+of+Commercial+Government+and+Legacy+Software) |
| TO-10 | Should | Generate a software bill of materials (SBOM) with every release build, including component hashes, licences and the build context. | You can then tell within minutes whether a newly published vulnerability affects a version in the field. The July 2026 joint guidance asks for one per software version. | QA | [Joint SBOM guidance, 2026](https://www.ic3.gov/CSA/2026/260729.pdf) |
| TO-11 | Optional | Try new compiler analyses in a job that does not block merges, for example Clang 23’s -Wlifetime-safety-permissive. Turn one into a gate only when fewer than 10% of its findings are unhelpful. | The lifetime check finds dangling pointers and views at compile time, but its documentation calls it bug finding, not proof. The 10% limit is Google’s. | QA | [Clang: lifetime safety](https://releases.llvm.org/23.1.0/tools/clang/docs/LifetimeSafety.html); [Sadowski et al., CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf) |
| TO-12 | If used | Roll out over-the-air updates in groups, with an error limit that stops the rollout and a tested way back to the last good version. Treat configuration, map and model files the same way. | It limits a bad release to a few vehicles. CrowdStrike’s 2024 content update had no staged rollout. | QA | [Eclipse hawkBit: rollouts](https://raw.githubusercontent.com/eclipse-hawkbit/hawkbit/master/docs/rollout-management.md); [CrowdStrike root cause analysis](https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf) |
| TO-13 | If used | Treat code written with an AI assistant as handwritten: same rules, same gates, same review. The engineer who submits it must be able to explain it. An AI tool is never the only reviewer, or the only author of the tests, for the same code. | In a 2025 study, none of five popular language models produced fully MISRA-compliant C++, even with clear prompts. For airborne software, agree the use with the authority first. | QA | [Umer: LLMs and MISRA C++ (abstract)](https://arxiv.org/abs/2506.23535); [EASA AI concept paper, draft issue 03](https://www.easa.europa.eu/sites/default/files/dfu/easa_concept_paper_guidance_for_artificial_intelligence_applications_proposed_issue_03.pdf) |

### Minimum tool set

These tools are enough to run the checks in [chapter 10](#10-checklists-for-merge-review-and-release). Most are free, so buy the commercial ones only for the code that needs them. A tool whose output counts as certification evidence has to be qualified (TO-07).

| Job | Tool | Cost | Rules |
| --- | --- | --- | --- |
| Compile the product and run the analysis builds | The frozen product compiler, plus Clang for the analyses that only Clang has | Free, apart from a qualified product compiler | B-01, V-01, V-07 |
| Find coding errors | Compiler warnings and clang-tidy | Free | V-07 |
| Check MISRA C++:2023 | A commercial checker, for example [Cppcheck Premium](https://cppcheck.sourceforge.io/). [GitHub’s CodeQL queries](https://raw.githubusercontent.com/github/codeql-coding-standards/main/README.md) are open source, but [private code needs a paid licence](https://raw.githubusercontent.com/github/codeql-cli-binaries/main/LICENSE.md) | Commercial | V-07, V-13 |
| Find runtime errors during tests | ASan, UBSan, TSan and RTSan in Clang | Free | FS-26, V-02 |
| Measure coverage up to MC/DC | [GCC 14](https://gcc.gnu.org/onlinedocs/gcc-14.1.0/gcc/Instrumentation-Options.html) with -fcondition-coverage, or [Clang](https://clang.llvm.org/docs/SourceBasedCodeCoverage.html) with -fcoverage-mcdc (Clang 18 or later) | Free, not qualified | V-08 to V-10 |
| Test the tests | [Mull](https://raw.githubusercontent.com/mull-project/mull/main/README.md), a mutation tool for C and C++ | Free | V-16 |
| Fuzz parsers | [AFL++](https://raw.githubusercontent.com/AFLplusplus/AFLplusplus/stable/README.md). [libFuzzer](https://llvm.org/docs/LibFuzzer.html) still gets bug fixes but no new features | Free. AFL++ is under the AGPL; the part linked into your test build is under Apache 2.0 | FS-26 |
| Prove that nothing allocates | A counting allocator, and heaptrack | Free | M-12 |
| Qualify a Linux platform | cyclictest and rtla | Free | V-04 |
| Bound the worst-case time | [aiT](https://www.absint.com/ait/index.htm) or [RapiTime](https://www.rapitasystems.com/products/rapitime) | Commercial, for safety-critical tasks | V-05, V-06 |
| Prove that runtime errors are absent | [Astrée](https://www.absint.com/astree/index.htm) | Commercial, for safety-critical components | V-14 |

### Tools and libraries on Awesome Perf C++, rated for real-time work

| Name | What it does | Platforms | RT fit |
| --- | --- | --- | --- |
| [Tracy](https://github.com/wolfpld/tracy) | Instrumentation plus sampling, CPU/GPU timelines, about 2.25 ns per zone | Windows, Linux x86/ARM, Android, QNX, macOS | Good: best fit for on-target soft-RT tracing; enable on-demand mode |
| [Linux perf](https://perfwiki.github.io/main/tutorial/) | Counting and sampling with hardware counters | Any Linux, including ARM | Good on embedded Linux and PREEMPT\_RT; not on a bare RTOS |
| [heaptrack](https://github.com/KDE/heaptrack) | Records every allocation with a stack trace | Linux; records on device, analyses on host | Good: proves zero allocations after init |
| [Compiler Explorer](https://godbolt.org/) | Shows generated assembly, remarks, stack usage | Web | Good: codegen review for hot kernels |
| [Nsight Systems](https://developer.nvidia.com/nsight-systems) | System-wide CPU and GPU timeline | DRIVE, Jetson, desktop | Good on NVIDIA ADAS targets; overhead not published |
| [Snapdragon Profiler](https://www.qualcomm.com/developer/software/snapdragon-profiler) | CPU, GPU and DSP data from 150+ counters | Snapdragon SoCs | Good on Snapdragon cockpit and ADAS parts |
| [Valgrind](https://valgrind.org/) | Memcheck, cache and call-graph profilers, thread checkers | Linux incl. ARM, others | Host and SIL only; never for timing |
| [gperftools](https://github.com/gperftools/gperftools) | Sampling CPU profiler, heap profiler, TCMalloc | Linux, partial elsewhere | Host only |
| [Intel VTune](https://www.intel.com/content/www/us/en/developer/tools/oneapi/vtune-profiler.html) | Hotspot, microarchitecture, memory and threading analysis | Intel x86 | Host only |
| [Intel Advisor](https://www.intel.com/content/www/us/en/developer/tools/oneapi/advisor.html) | Vectorisation, roofline, threading prototyping | Intel x86 and GPUs | Host only |
| [Nsight Compute](https://developer.nvidia.com/nsight-compute) | Per-kernel CUDA metrics | CUDA platforms | Host-side kernel tuning |
| [uops.info](https://uops.info/) | Measured x86 instruction latency and throughput | x86 data only | Host only; no ARM data |
| [AMD uProf](https://www.amd.com/en/developer/uprof.html) | CPU profiler with AMD counters | AMD x86 | Host only |
| [TAU](https://www.cs.uoregon.edu/research/tau/home.php) | Profiling and tracing of parallel apps | HPC platforms | Host only |
| [Very Sleepy](https://github.com/VerySleepy/verysleepy), [Visual Studio profiler](https://learn.microsoft.com/en-us/visualstudio/profiling/beginners-guide-to-performance-profiling), [Windows Performance Toolkit](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/) | Sampling and ETW tracing | Windows | Host simulation builds only |
| [Deleaker](https://www.softanics.com/deleaker), [WonderLeak](https://www.relyze.com/wonderleak.html) | Heap and handle leak detection | Windows | Host only |
| [OProfile](https://oprofile.sourceforge.io/about/) | Statistical profiler on perf\_events | Linux | Superseded by perf |
| [CodeXL](https://github.com/GPUOpen-Archive/CodeXL), [AQTime](https://support.smartbear.com/aqtime/docs/), [GlowCode](http://www.glowcode.com/summary1_gc.htm), [Proffy](https://github.com/pauldoo/proffy), Oracle Developer Studio | Legacy profilers | Windows / Oracle | Unsuitable: archived, end-of-life or niche |
| [Google Benchmark](https://github.com/google/benchmark) | Microbenchmark harness; DoNotOptimize, repetitions, custom statistics | Host | Host harness; add a max statistic |
| [Celero](https://github.com/DigitalInBlue/Celero) | Baseline comparison, bootstrap CI, warm-up, timer calibration | Host | Host harness; good CI regression gate |
| [Hayai](https://github.com/nickbruun/hayai), [Nonius](https://github.com/libnonius/nonius) | Benchmark frameworks | Host | Unsuitable: archived or historical |
| [fast\_float](https://github.com/fastfloat/fast_float) | from\_chars-style float parsing; no allocation, no exceptions, locale-free | Header-only, any endianness | Good |
| [Highway](https://github.com/google/highway) | Portable SIMD for x86, NEON/SVE, RISC-V and more | C++17 | Good with static dispatch only |
| [mimalloc](https://github.com/microsoft/mimalloc) | General-purpose allocator | Desktop OSes, QNX, Android | Init or non-RT partitions only |
| [oneTBB](https://github.com/uxlfoundation/oneTBB) | Work-stealing tasks, concurrent containers, scalable allocator | Desktop OSes | Unsuitable for hard RT |
| [simdjson](https://github.com/simdjson/simdjson) | SIMD JSON parser | x64, ARM64 and others | Host and tooling only (allocates; throws by default) |
| [UltrafastSecp256k1](https://github.com/shrec/UltrafastSecp256k1) | secp256k1 crypto with a verified constant-time path | CPU, GPU, ESP32, Cortex-M | Plausible for secure-comms modules; no external audit |

## 10. Checklists for merge, review and release

Three short lists replace one long one: what a tool blocks, what a person asks in review, and what has to be proven before a release. Together they cover every Must. The rule IDs lead to the reasons.

### Merge gate: checked by tools

A failed row blocks the merge. A failed nightly row blocks all further merges until it is fixed or reverted.

| Check | How | When | Rules |
| --- | --- | --- | --- |
| Compiler, language version and flags match the frozen list; fast-math off, library hardening on | A script compares the build log with the list | Every merge | B-01, B-02, B-08 |
| No new warning or finding in new or changed code | Compiler warnings as errors, clang-tidy, your MISRA checker | Every merge | V-07 |
| No allocation, lock, sleep, exception or banned call in real-time functions | -Wfunction-effects in Clang, a list of banned names, cppcoreguidelines-no-malloc | Every merge | M-01, C-03, API-01, L-01, S-31 |
| Every atomic is lock-free | static\_assert | Every merge | C-06 |
| No recursion, goto or setjmp | misc-no-recursion, which sees one file at a time, so the call graph of the stack check must have no cycle either; cppcoreguidelines-avoid-goto; modernize-avoid-setjmp-longjmp (cert-err52-cpp before clang-tidy 22) | Every merge | S-01 |
| Every stack stays below its limit | -Wstack-usage= in GCC, -Wvla and -Walloca, plus the sum over the deepest call chain | Every merge | M-10 |
| No narrowing conversion and no mixed signs | -Wconversion, -Wsign-conversion and -Wsign-compare as errors | Every merge | L-08, N-05 |
| Everything is initialised | cppcoreguidelines-init-variables, cppcoreguidelines-pro-type-member-init | Every merge | S-27 |
| No result or error is ignored | The nodiscard attribute with -Wunused-result | Every merge | S-11 |
| Unit tests and a short simulation suite pass | Separate builds: ASan with UBSan, TSan, MemorySanitizer (or a Valgrind run), and RTSan with a counting allocator | Every merge | FS-26, S-09, N-07, M-12 |
| Changed parsers survive fuzzing | 15 minutes per parser, which is [enough to find important bugs](https://arxiv.org/abs/2205.14964) | Every merge that touches one | FS-26 |
| Changed parameter and configuration files load and pass their range checks | The product’s own loader runs in a test | Every merge that touches one | V-20 |
| Tests notice deliberate faults in changed safety-critical lines | A mutation tool, on changed lines only. The review shows every fault that no test noticed, and each gets a test or a reason | Every merge that touches them | V-16 |
| The full simulation suite, long fuzzing and HIL tests pass | On the build servers and the test benches | Nightly | FS-26, V-11 |
| Every check still finds its planted violation | A small file with one violation per check | Nightly, and after every tool update | TO-08 |

Run as much as you can in simulation. Of 228 past ArduPilot bugs, [only 10 needed real hardware](https://www.clairelegoues.com/assets/papers/TimperleyCrashing2018.pdf) to show up. That study says nothing about timing faults, which still need the target.

### Review: ten questions for a person

For this guide, GCC 15.2, Clang 21 and clang-tidy 21 were run on code with planted faults. None of them caught a division by a variable that nobody checks, or x = x + 1 on an atomic. Questions like these need a person who understands the system:

1. **Time:** does every new or changed task have a budget in numbers, an absolute deadline and a defined reaction to an overrun? (P-01, LP-02, LP-03)
2. **Loop content:** does the real-time loop do anything that belongs in start-up or in another thread, such as opening files, logging or sending? (LP-01, LP-05)
3. **Shared data:** who owns each shared variable, and could an interrupt or a higher-priority task catch it half updated? (C-01, C-07)
4. **Limits:** what happens when a buffer is full, a loop reaches its limit or a divisor is zero? (M-02, S-02, N-08)
5. **Units and counters:** does every interface state its units, and does every counter survive its wrap? (FS-01, TM-01)
6. **Inputs:** what does the code do with an input that is missing, stuck, late or out of range? How long does it hold the old value, and could it reject a healthy sensor for ever? (IN-01 to IN-04)
7. **Outputs:** does every actuator command pass the limiting stage, does every integrator stop at the limit, and is every change of mode bumpless? (CL-04, CL-05, CL-06)
8. **Fault reaction:** is the reaction to each fault written down, is it fast enough, and is it safer than the fault itself? (MO-03, MO-11, S-16)
9. **Start, restart and modes:** is every output safe at boot, after a reset, during a supply dip and in every mode, and which state has to survive? (MO-01, MO-02, MO-04 to MO-06)
10. **Independence:** does a monitor share a sensor, data or a thread with what it checks, and could one sensor trigger a dangerous action? (IN-06, IN-07, AR-19)

### Release: evidence on file

- [ ] Worst-case time and stack use of every task, measured on the target under the worst conditions and compared with the budget, with the response-time analysis (P-01, T-09, AR-10, S-34)
- [ ] Latency, jitter and stability margin of every control loop (CL-03)
- [ ] Overrun counters from all test runs, with every overrun explained (AR-09)
- [ ] 72 hours without a restart, or twice the longest power-on time if that is shorter, with memory use, counters and clock drift plotted (TM-03)
- [ ] Fault-injection results: every fault detected, the right reaction within its time limit, no false alarms (V-12, MO-11)
- [ ] Requirements traced to tests in both directions, and a coverage report with every gap explained (V-22, V-09)
- [ ] A boot and test report for every supported board, with the firmware hash (V-15)
- [ ] One uninterrupted end-to-end run of the exact configuration on the highest-level rig you control, and a polarity test from sensor to actuator (V-19)
- [ ] An impact analysis for every change since the last release, with the results of the tests it asked for (V-17)
- [ ] Every parameter and configuration file, tested in the software that reads it (V-20)
- [ ] Third-party components: proof that each is good enough, settings and reported defects reviewed, bill of materials stored (TO-09, TO-10)
- [ ] Known problems of the compiler and errata of the processor checked (B-18)
- [ ] For safety-critical code, every alarm of the sound analyser resolved or justified (V-14)
- [ ] No reset, overrun or anomaly without a known cause (V-18)
- [ ] Deviations approved and none expired, with the MISRA compliance summary (V-13)
- [ ] Evidence for the If used rules that apply, such as the platform latency test on Linux (V-04)

## 11. Safety-standard cross-reference

The language standards cover how to write C++ safely. They say almost nothing about threads and timing: MISRA C++:2023 and JSF have no rule on threads, atomics or deadlines. Chapters 4, 5, 12 and 13 fill that gap.

MISRA and AUTOSAR numbers were checked in December 2026 against [GitHub’s public CodeQL rule list](https://github.com/github/codeql-coding-standards), and JSF numbers against the [public JSF text](https://www.stroustrup.com/JSF-AV-rules.pdf). For MISRA, M is mandatory, R required and A advisory. ISO 26262 and DO-178C references come from general knowledge. Use the licensed texts for a compliance claim.

| Topic | Rules here | MISRA C++:2023 | AUTOSAR C++14 (legacy) | JSF AV C++ | ISO 26262 and DO-178C |
| --- | --- | --- | --- | --- | --- |
| No dynamic memory after init | M-01 to M-04, M-12, M-13, RO-01, TO-09 | 21.6.1 (A), 21.6.2 (R), 21.6.3 (R) | A18-5-1, A18-5-5, A18-5-7 | 206 | 26262-6: no dynamic objects. DO-332: memory management |
| Exceptions | L-01, B-07, API-03, S-15 | 18.1.1 (R), 18.3.1 (A), 18.4.1 (R), 18.5.1 (A), 18.5.2 (A) | A15-0-6 to A15-0-8, A15-5-1 to A15-5-3 | 208 | DO-332: exception handling |
| Control flow, recursion, stack use | S-01 to S-05, M-10, S-34 | 8.2.10 (R), 9.4.1 (R), 9.4.2 (R), 9.5.1 (A), 9.6.1 (A), 21.10.2 (R) | A6-5-2, A6-6-1, A7-5-2, M6-4-2, M17-0-5 | 20, 119, 189, 194 | 26262-6: no recursion, no unconditional jumps. DO-178C 6.3.4: stack usage |
| Error indicators and return values | S-11, S-16, AR-16, MO-03 | 0.1.2 (R) | A0-1-2, M0-3-2 | 115 | 26262-6: error detection and handling |
| Initialisation | S-27, S-28, API-04, L-06 | 6.7.1 (R), 6.7.2 (R), 11.6.1 (A), 11.6.2 (M), 15.1.4 (A), 28.6.3 (R) | A3-3-2, A7-1-2, A8-5-0, A12-1-1, A12-8-3 | 142, 214 | 26262-6: initialisation of variables |
| Undefined and unspecified behaviour | S-09, L-10, X-01 | 4.1.3 (R), 4.6.1 (R) | A5-0-1 | 204.1 | DO-178C: robustness tests |
| Overflow, shifts, division by zero | N-07, N-08, TM-01 | 4.1.3 (R), 8.20.1 (A) | A4-7-1, A5-6-1 | 164, 203, 212 | DO-178C 6.3.4: arithmetic overflow |
| Implicit conversions, integer types | L-08, N-05, N-10, S-24 | 6.9.2 (A), 7.0.1 to 7.0.6 (R), 10.2.1 (R) | A3-9-1, A7-2-1, A7-2-2, M5-0-3 to M5-0-6 | 162, 180, 209 | 26262-6: no implicit type conversions |
| Floating point | N-01 to N-06, B-02, B-03 | Dir 0.3.1 (A) | A0-4-1, A0-4-4, M6-2-2 | 146, 197, 202 | Record flush-to-zero and relaxed-math settings as numerical deviations |
| Casts and type punning | L-03, L-09, S-26, D-10 | 8.2.1 to 8.2.5 (R), 12.3.1 (R), 24.5.2 (R) | A5-2-1 to A5-2-4, A9-5-1 | 153, 178, 182, 185 | DO-332: type consistency |
| Inheritance | L-05 | 13.1.1 (A), 13.1.2 (R) | A10-1-1 | 88 | DO-332: inheritance |
| Arrays and pointers | S-29, D-01 | 7.11.2 (R), 11.3.1 (A) | A18-1-1 | 97 | 26262-6: limited use of pointers |
| Bit-fields and volatile | S-25, C-01, C-18 | 10.1.2 (R), 12.2.1 (A), 12.2.2 (R), 12.2.3 (R) | A2-11-1, A9-6-2, M9-6-4 | 154, 205 | – |
| Unreachable and dead code | S-07, V-09 | 0.0.1 (R), 0.1.1 (A), 0.2.1 to 0.2.4 | M0-1-1, M0-1-9 | 186 | DO-178C 6.4.4.3: structural coverage analysis |
| Library calls to avoid | L-07, N-13, N-15, S-10 | 21.2.1 (R), 21.10.1 (R), 30.0.1 (R) | A18-0-2, A18-9-1, A26-5-1, A26-5-2, M27-0-1 | 23, 24 | – |
| Macros, assembly, pragmas, extensions | S-08, P-13, L-10, B-11 | 4.1.1 (R), 10.4.1 (R), 19.0.2 (R), 19.6.1 (A) | A1-1-1, A7-4-1, A16-0-1, A16-7-1 | 29 | 26262-6: use of language subsets |
| Code size and complexity | S-06 | None | A1-4-1 | 1, 3 | 26262-6: low complexity. NASA NPR 7150.2D 3.7.5: 15 or lower for safety-critical code |
| Threads, atomics, queues | C-01 to C-18, MC-02, X-01, X-04, X-05, S-31, S-32 | None | None | None | 26262-6 Annex D: timing and execution. CERT CON50-CPP to CON56-CPP cover locks |
| Timing evidence | P-01, P-08, T-09 to T-17, V-05, V-06, AR-10, CL-03, TM-03 | None | A15-0-7, A15-0-8 for exceptions only | None | 26262-6 clause 7: upper estimate of execution time. DO-178C 6.3.4: worst-case timing |
| Overruns, supervision, watchdog | LP-03, AR-09, AR-19, AU-12 to AU-14, MO-04, MO-07, IN-05, IN-07 | None | None | None | 26262-6 Annex D: timing and execution |
| Message integrity | AU-09, AU-10, FS-01, FS-29, IN-01, MO-09 | None | None | None | 26262-6 Annex D: exchange of information |
| Memory protection, partitioning | AR-06, RO-06 to RO-09, S-34, DI-01 to DI-03 | None | None | None | 26262-6 Annex D: memory. ARINC 653 |
| Multicore interference | C-02, C-12, AU-16 to AU-20 | None | None | None | AMC 20-193 and AC 20-193. 26262-6 Annex D |
| Frozen build, tool qualification | B-01, B-04, B-05, B-08, B-17, B-18, TO-07 to TO-09, V-15, V-20 | 4.1.1 (R) | A1-1-1 | None | 26262-8 clause 11. DO-330. DO-178C: configuration management |
| Coverage, fault injection, deviations | V-08 to V-13, V-16, V-17, V-22 | MISRA Compliance:2020 | None | None | 26262-6: structural coverage, fault injection. DO-178C 6.4.4. NASA NPR 7150.2D 3.7.4: 100% MC/DC for safety-critical code |
| Inputs, control loops and modes | IN-01 to IN-08, CL-01 to CL-08, MO-01 to MO-11 | None | None | None | 14 CFR 25.1329 and 33.28: transients at mode, sensor and channel changes. NASA NPR 7150.2D 3.7.3: safety-critical software |

### Where performance advice and safety rules pull apart

- **Exceptions.** The Core Guidelines argue against banning them, AUTOSAR allows bounded use, and JSF bans them. This guide (L-01) keeps them out of RT paths because unwinding time is hard to bound.
- **Flush-to-zero.** It removes the denormal timing hazard (N-01) but deviates from IEEE 754 (AUTOSAR A0-4-1). It needs a documented numerical justification.
- **Hardening and assertions.** They replace undefined behaviour with termination (B-08, L-02). The system must map that termination to a safe state (P-10).
- **Optimiser hints.** restrict, \_\_builtin\_assume and vectorisation pragmas speed up code but are extensions and can introduce undefined behaviour (L-10, B-11). Each use needs a deviation record.
- **PGO and LTO.** Common throughput advice (Meyers, C++ Best Practices) conflicts with object-code traceability. This guide bans PGO in certified builds (B-04) and freezes any LTO configuration (B-05).

## 12. OS setup, real-time-safe APIs and data exchange

The OS rules assume Linux with PREEMPT\_RT, since that is what the public sources document. On an RTOS or a hypervisor partition the same ideas apply: isolate, pin, pre-create and never block.

### OS and scheduling setup (Linux PREEMPT\_RT)

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| OS-01 | If used | Isolate RT cores with a cgroup v2 cpuset partition set to “isolated”, and pin every RT thread to one CPU. Use isolcpus= only for its managed\_irq option, or where cgroup v2 is not available. | The kernel guide recommends isolated partitions because they can be changed at run time, while isolcpus= needs a reboot. Either way the scheduler only stops placing other work there; it does not pin your threads. | RT+ | [Kernel: CPU isolation](https://docs.kernel.org/admin-guide/cpu-isolation.html); [Kernel: cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html); [Ubuntu RT: CPU boot configs](https://ubuntu.com/real-time/docs/latest/how-to/cpu-boot-configs) |
| OS-02 | If used | Steer interrupts to housekeeping cores with irqaffinity=, and check which softirqs still run on the isolated cores. | IRQ handling is a major jitter source on a core that should be quiet. | RT+ | [Ubuntu RT: CPU boot configs](https://ubuntu.com/real-time/docs/latest/how-to/cpu-boot-configs) |
| OS-03 | If used | Keep the regular tick on cores that run periodic loops. Use nohz\_full= only on a core with a single compute-bound or polling RT thread (C-12). Move RCU threads and interrupts to housekeeping cores. | The kernel’s real-time guide advises against tickless modes for periodic work such as control loops, because they can lengthen the switch from kernel to user space. With nohz\_full= the tick stops only while one task is runnable, and RCU callbacks are already offloaded. | RT+ | [Kernel: real-time configuration](https://docs.kernel.org/core-api/real-time/kernel-configuration.html); [Kernel: NO\_HZ](https://docs.kernel.org/timers/no_hz.html) |
| OS-04 | If used | Block in every cycle and never busy-wait, except in one polling thread that is alone on its own nohz\_full core (OS-03). Keep normal tasks off RT cores. Switch the kernel’s starvation protection off only on purpose, at boot, with a hardware watchdog in place. | Up to Linux 6.11, RT tasks are throttled after 950 ms in every second. From 6.12 on, a “fair server” instead gives starved normal tasks up to 50 ms in every second. Both look like a random deadline miss, and sched\_rt\_runtime\_us=-1 no longer switches the newer one off. | RT+ | [Kernel commit: throttling removed](https://github.com/torvalds/linux/commit/5f6bd380c7bdbe10f7b4e8ddcceed60ce0714c6d); [Kernel commit: fair server](https://github.com/torvalds/linux/commit/557a6bfc662c4d560f909b78adb1270c9862efa8); [Kernel: sched-rt-group](https://docs.kernel.org/scheduler/sched-rt-group.html) |
| OS-05 | If used | Choose every SCHED\_FIFO or SCHED\_RR priority between 1 and 98, and relative to the interrupt threads, which run at 50 by default. Raise the interrupt thread that feeds a loop above that loop. SCHED\_DEADLINE has no priority: it takes a runtime, a deadline and a period, and only a cpuset partition can confine it to certain cores. | A loop that runs above the interrupt thread it waits for can hold up its own input. Priority 99 is reserved for critical kernel threads such as watchdogs and migration. | RT+ | [ROS 2: real-time background](https://design.ros2.org/articles/realtime_background.html); [Kernel: sched\_set\_fifo](https://github.com/torvalds/linux/blob/master/kernel/sched/syscalls.c); [Kernel: SCHED\_DEADLINE](https://docs.kernel.org/scheduler/sched-deadline.html) |
| OS-06 | If used | Hold /dev/cpu\_dma\_latency open with 0 written to it for the life of the process. | This blocks deep C-states, whose exit latency adds wake-up jitter. The request ends when the file descriptor closes. It costs power. | RT+ | [Kernel: PM QoS](https://docs.kernel.org/power/pm_qos_interface.html) |
| OS-07 | If used | Create every thread during init and never fork() a running RT process. | Thread creation time is unbounded, and fork's copy-on-write causes page faults in the parent. | RT+ | [ROS 2: real-time background](https://design.ros2.org/articles/realtime_background.html) |
| OS-09 | If used | At start-up, check the clock source, the CPU partition, the fair-server setting and that the kernel is a PREEMPT\_RT build. Refuse to enter real-time mode if one is wrong. | Kernel defaults changed in 6.12 and again in 7.2, and a wrong setting gives no error. With the wrong clock source, even reading the time becomes a system call (T-13). | RT+ | [Kernel: real-time configuration](https://docs.kernel.org/core-api/real-time/kernel-configuration.html); [Kernel commit: new default in 7.2](https://github.com/torvalds/linux/commit/c2e390197ad1360db6686a8c89abaafaf83adf72) |

### Interrupts and DMA on microcontrollers

These rules apply when you write interrupt handlers or DMA code yourself. On Linux, the kernel does this work.

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| MC-01 | If used | State the longest run time and the highest rate of every interrupt. Limit any source that can exceed its rate, for example by switching that interrupt off until the next period. Measure the longest time your code keeps interrupts off, and count all of it in the response-time analysis (AR-10). | Interrupts run before every task, so one noisy signal can take the whole processor. A loose wire can cause 500 interrupts per second, a CAN bus 15,000. On Apollo 11, a radar interface stole about 13% of the computer’s time, which led to five program alarms during the landing. | RT+ | [Regehr: safe and structured use of interrupts](https://www-old.cs.utah.edu/~regehr/papers/interrupt_chapter.pdf); [Regehr and Duongsaa, LCTES 2005](https://users.cs.utah.edu/~regehr/papers/lctes05/regehr-lctes05.pdf); [Eyles: Tales from the Lunar Module Guidance Computer](https://www.doneyles.com/LM/Tales.html) |
| MC-02 | If used | Share data with an interrupt handler only through a lock-free atomic, through a queue (C-04), or with that interrupt switched off for a short, measured time. volatile alone is not enough. Keep the handler short: acknowledge the device, copy the data, wake the task. | The handler can run between any two instructions, so a task can read a 64-bit value or a struct that is half updated. volatile makes nothing atomic (C-18). | RT+ | [Regehr: safe and structured use of interrupts](https://www-old.cs.utah.edu/~regehr/papers/interrupt_chapter.pdf) |
| MC-03 | If used | Put DMA buffers into memory that the data cache does not cover. If you cannot, align each buffer to whole cache lines, clean the cache before the DMA reads the buffer, and invalidate it after the DMA has written and before the CPU reads. Never touch a buffer while the DMA owns it. | On many microcontrollers the DMA does not see the cache. The CPU can then read old data, or a late cache write can destroy new data. ST recommends uncached memory for DMA buffers on its Cortex-M7 parts. | RT+ | [ST AN4839](https://www.st.com/resource/en/application_note/an4839-level-1-cache-on-stm32f7-series-and-stm32h7-series-stmicroelectronics.pdf); [Zephyr: cache guide](https://docs.zephyrproject.org/latest/hardware/cache/guide.html) |

### Real-time-safe API usage

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| API-01 | Must | Keep a banned list for RT code: std::function, std::any, coroutines, throwing, stable\_sort, stable\_partition, inplace\_merge, parallel algorithms, std::rand and the random distributions, and every synchronisation primitive that C-03 does not allow. std::array, pair, tuple, optional, variant, lambdas and most algorithms are fine. | These either allocate, may allocate or have no bounded cost. | RT+ | [Antonov's notes on Doumler, CppCon 2021](https://vladiant.github.io/blog/2022/07/09/real-time-cpp-programming) |
| API-03 | Should | Do not call at(), optional::value() or expected::value() in RT code. Check explicitly, then use operator\[\] or operator\*. | They throw on failure, which pulls exception machinery into the hot path. | RT+ | [Clang: function effect analysis](https://clang.llvm.org/docs/FunctionEffectAnalysis.html) |
| API-04 | Should | No function-local static or thread\_local in RT code. Use objects initialised before the RT phase starts. | Each access pays a guard check, and the first access may take a lock. Clang's nonblocking analysis flags both. MISRA C++:2023 rule 6.7.1 bans local statics outright. | RT+ | [Cook slides](https://www.smallake.kr/wp-content/uploads/2023/04/When-a-Microsecond-Is-an-Eternity-Carl-Cook-CppCon-2017.pdf); [Clang: function effect analysis](https://clang.llvm.org/docs/FunctionEffectAnalysis.html) |
| API-06 | Should | Audit math library calls whose cost depends on the input, and prefer bounded-cost approximations on RT paths. | A rare input can cost orders of magnitude more. glibc before 2.28 had such a path in pow: 53 ns against 63–478 µs in Cook's example. Version 2.28 removed it, so test the library you ship. | RT+ | [Cook slides](https://www.smallake.kr/wp-content/uploads/2023/04/When-a-Microsecond-Is-an-Eternity-Carl-Cook-CppCon-2017.pdf); [glibc: remove slow paths from pow](https://github.com/bminor/glibc/commit/c3d466cba1692708a19c6ff829d0386c83a0c6e5) |

### Inter-thread data exchange

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| X-01 | If used | With one reader, use the triple buffer from chapter 4. With several readers, use a seqlock: copy the payload with relaxed atomic words, put a release fence after the writer makes the counter odd, and an acquire fence before the reader checks the counter again. Cap the reader’s retries, and limit the age of the value it falls back to (IN-03). | A plain memcpy is a data race (undefined behaviour), even though torn reads are discarded. Uncapped retries make the reader's time unbounded. P1478 describes a ready-made atomic copy, but for a Technical Specification, not for the C++ standard. | RT+ | [P1478R8](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2022/p1478r8.html); [Gross slides](https://github.com/CppCon/CppCon2024/blob/main/Presentations/When_Nanoseconds_Matter.pdf) |
| X-04 | If used | For fan-out, use a bounded SPMC queue where readers never write writer state, and detect overrun on the reader side. | Shared cache lines are touched rarely, and a slow reader cannot stall the writer. | RT+ | [Gross slides](https://github.com/CppCon/CppCon2024/blob/main/Presentations/When_Nanoseconds_Matter.pdf) |
| X-05 | If used | Between processes, use shared memory with exactly one writer, plain data, offsets instead of pointers, and a versioned header (magic number, version, sizes, origin ID, sequence number). | No kernel calls on the data path, and process separation limits how far a fault spreads. Each process maps the segment at a different address, so a stored pointer is wrong in the other one. | RT+ | [Gross slides](https://github.com/CppCon/CppCon2024/blob/main/Presentations/When_Nanoseconds_Matter.pdf); [iceoryx chunk header design](https://github.com/eclipse-iceoryx/iceoryx/blob/main/doc/design/chunk_header.md) |

### Cyclic loop structure and logging

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| LP-01 | Must | Split the program into non-RT init, the RT loop and non-RT teardown. File opens, thread creation, large buffers and connection set-up happen only in init, and outgoing messages are pre-built there. | The RT phase then has a small, reviewable set of allowed operations. | RT+ | [ROS 2: real-time background](https://design.ros2.org/articles/realtime_background.html); [ros2\_control hardware components](https://control.ros.org/master/doc/ros2_control/hardware_interface/doc/writing_new_hardware_component.html); [Orocos task context](https://docs.orocos.org/rtt/orocos-task-context.html) |
| LP-02 | Must | Release each period from an absolute time base, never with a relative delay: a hardware timer, an AUTOSAR schedule table, vTaskDelayUntil on FreeRTOS, or clock\_nanosleep with CLOCK\_MONOTONIC and TIMER\_ABSTIME on POSIX systems, as in the run\_loop sample below. A loop that a sensor or a crank angle triggers needs a timeout instead (FS-11). | With a relative delay, the run time of every cycle adds to the period, so the loop drifts. On Linux, CLOCK\_REALTIME jumps when the clock is set, and clock\_nanosleep returns its error number instead of setting errno. After EINTR, call it again with the same deadline. | RT+ | [clock\_nanosleep(2)](https://man7.org/linux/man-pages/man2/clock_nanosleep.2.html); [FreeRTOS Kernel Book ch. 4](https://github.com/FreeRTOS/FreeRTOS-Kernel-Book/blob/main/ch04.md); [AUTOSAR OS R22-11](https://www.autosar.org/fileadmin/standards/R22-11/CP/AUTOSAR_SWS_OS.pdf) |
| LP-03 | Must | Define the overrun policy explicitly and count overruns. By default, skip whole periods so the loop keeps its phase. | An implicit policy turns one overrun into a burst of back-to-back cycles. Restarting the schedule from the current time loses the phase between rates. | RT+ | [clock\_nanosleep(2)](https://man7.org/linux/man-pages/man2/clock_nanosleep.2.html); AR-09 |
| LP-05 | Must | RT threads only push compact binary log records (timestamp, IDs, raw values) into a queue. A non-RT thread formats them and does all storage I/O. | Formatting and I/O are unbounded and may block. Storage latency has long, unpredictable tails. | RT+ | [Gross slides](https://github.com/CppCon/CppCon2024/blob/main/Presentations/When_Nanoseconds_Matter.pdf); [ROS 2: real-time background](https://design.ros2.org/articles/realtime_background.html); [ArduPilot threading](https://ardupilot.org/dev/docs/learning-ardupilot-threading.html) |

```cpp
// Absolute-deadline cyclic loop (Linux). step() is [[clang::nonblocking]].
constexpr std::int64_t kPeriodNs = 1'000'000;            // 1 kHz
static_assert(std::atomic<bool>::is_always_lock_free);   // C-06

std::int64_t now_ns() noexcept {
  timespec t{};
  // This call cannot fail: the clock and the pointer are valid.
  (void)clock_gettime(CLOCK_MONOTONIC, &t);
  return std::int64_t{t.tv_sec} * 1'000'000'000 + t.tv_nsec;
}

void run_loop(const std::atomic<bool>& stop) noexcept {
  std::int64_t next = now_ns() + kPeriodNs;
  while (!stop.load(std::memory_order_relaxed)) {
    const timespec ts{next / 1'000'000'000, next % 1'000'000'000};
    int rc = 0;
    do {   // returns the error, does not set errno
      rc = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, nullptr);
    } while (rc == EINTR);
    if (rc != 0) { fault(Fault::Timer); return; }        // never free-run
    step();
    next += kPeriodNs;
    // Overran the next release: skip whole periods, keep the phase (LP-03).
    if (const std::int64_t late = now_ns() - next; late > 0) {
      const std::int64_t missed = late / kPeriodNs + 1;
      overruns += missed;            // the health monitor sets the limit
      next += missed * kPeriodNs;
    }
  }
}
```

## 13. Architecture and design patterns

Fix the structure at start-up: a static wiring of components, a fixed set of rates, a fixed memory budget. After that, the only things that change are values. Most of these patterns come from flight frameworks (NASA F´, QP) and embedded C++ libraries (ETL, mp-units, CNL).

### Components and partitioning

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| AR-01 | Should | Let components talk only through typed ports or one message bus, wired in a static topology that is fixed at start-up. No component calls another directly or uses raw OS queues. | You can rewire for test, simulation or flight without touching component code. Ingenuity ran 11 deployments of the same components. | RT+ | [F´ overview](https://fprime.jpl.nasa.gov/overview/powerful-swa); [F´ framework reference](https://fprime.jpl.nasa.gov/devel/docs/reference/system-functional/framework/); [cFE Application Developer's Guide](https://github.com/nasa/cFE/blob/main/docs/cFE%20Application%20Developers%20Guide.md) |
| AR-04 | Should | Choose the execution model per job. Cyclic hard-deadline work goes in a passive component called by the scheduler. Cyclic work with asynchronous input uses a queued component that is drained inside the scheduled call. Event-driven work goes in an active component. | Moving cyclic work onto its own thread hides cycle slips instead of exposing them. | RT+ | [F´ component and port selection](https://fprime.jpl.nasa.gov/devel/docs/user-manual/framework/component-and-port-selection/) |
| AR-06 | If used | Integrate mixed-criticality software with time and space partitioning. Give each partition its own memory, and protect its time with fixed windows in a repeating major frame or with enforced execution budgets. Use sampling ports (latest value) for periodic data and queuing ports (FIFO) for aperiodic data. | A fault or overrun in a lower-criticality partition cannot steal memory or time from a higher one. This is the ARINC 653 model. AMC 20-193 lets you verify applications separately, and determine their WCETs separately, only once you have shown robust time and resource partitioning. | RT+ | [FAA report AR-03/77 §3.3](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/03-77_COTS_RTOS.pdf); [arXiv 2312.01436](https://arxiv.org/pdf/2312.01436); [EASA AMC 20-193](https://www.easa.europa.eu/sites/default/files/dfu/annex_i_to_ed_decision_2022-001-r_amc_20-193_use_of_multi-core_processors_mcps.pdf) |
| AR-07 | Should | Hide hardware registers behind abstractions that are checked at compile time. Pass them in as a template parameter, so that a host test can replace the hardware with a fake. | Writes to reserved bits, field overflows and wrong masks become compile errors. Register code can be tested on the host, and several field writes can merge into one access. | RT+ | [Kvasir](https://github.com/kvasir-io/kvasir) |

### Scheduling model

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| AR-08 | Should | Where several RT tasks share a core (C-12), prefer a table-driven cyclic executive or rate groups with a fixed call order. | Timing can be checked offline and the order is the same every frame. | RT+ | [F´ ActiveRateGroup SDD](https://fprime.jpl.nasa.gov/devel/Svc/ActiveRateGroup/docs/sdd/) |
| AR-09 | Must | Detect every overrun. Keep per-period statistics for each periodic task: count, misses, and the minimum, maximum and mean response time from release to completion. Raise an event when a cycle starts before the previous one ends, count skipped runs separately, and export all of it as telemetry. | A slip that nobody counts is a deadline miss that nobody sees. The gap between the longest response time and the deadline is the measured margin. Execution time alone hides the time a task spends waiting for others. | RT+ | [F´ ActiveRateGroup SDD](https://fprime.jpl.nasa.gov/devel/Svc/ActiveRateGroup/docs/sdd/); [AP\_Scheduler.cpp](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_Scheduler/AP_Scheduler.cpp); [RTEMS rate-monotonic manager](https://docs.rtems.org/docs/6.2/c-user/rate-monotonic/background.html) |
| AR-10 | Must | With fixed priorities, give the task with the shortest deadline the highest priority, and prove every deadline by response-time analysis, including blocking, release jitter, context switches and interrupts. Analyse tasks that are triggered by crank angle at the top of every speed range, and define which work is dropped above which speed. | The right priority order alone does not guarantee deadlines once blocking, jitter and interrupts are counted. An engine task that runs at fixed crank angles loads the processor most at the highest speed of each range, which is why such tasks drop functions as the engine speeds up. | RT+ | [RTEMS rate-monotonic manager, schedulability analysis](https://docs.rtems.org/docs/6.2/c-user/rate-monotonic/background.html); [Buttazzo et al.: rate-adaptive tasks, DATE 2014](https://past.date-conference.com/date17/files/proceedings/2014/pdffiles/09.6_1.pdf); [Feld et al.: survey of rate-dependent tasks](https://www-users.york.ac.uk/~rd17/papers/Survey_AVR.pdf) |

### State machines and concurrency structure

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| AR-11 | Should | Structure event-driven software as active objects: private state, one event queue and one thread each. Others post messages that carry data, never function pointers. Process each event to completion, and never block inside a handler. Let one object own a shared resource and serve requests as events, instead of using a mutex. Periodic control loops stay plain cyclic tasks (AR-04). | Shared-nothing design removes most locks and the priority-inversion and data-race risks that come with them. Blocking inside a handler is the main source of missed deadlines and deadlock in event-driven systems. | RT+ | [QP: Active Object](https://www.state-machine.com/active-object/); JPL R6, R8; Core Guidelines CP.3, CP.31 |
| AR-14 | Should | Model mode logic as hierarchical state machines (entry/exit actions, initial and history transitions). Run them on fixed event pools and track queue and pool high-water marks. | Explicit states replace scattered mode flags. High-water marks turn queue sizing into measured evidence. | RT+ | [QP framework](https://www.state-machine.com/products/qp/) |
| AR-15 | Optional | For simpler machines, declare a compile-time transition table with guards and actions. | Boost.SML builds with -fno-exceptions, has O(1) dispatch, and costs about as much as an enum and switch. | RT+ | [Boost.SML](https://github.com/boost-ext/sml) |

### Error handling and fail-safe behaviour

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| AR-16 | Should | Use one error-reporting scheme across the codebase: a result type that holds a value or an error. Under C++17 that is one reviewed implementation of std::expected\<T, E>; the standard one needs C++23. Mark every fallible function \[\[nodiscard\]\]. No errno or other global error state, and no .value() in no-exception builds. | The result is stored inline with no heap, and mixed schemes lead to missed checks. GCC 15.2 and Clang 21 (with libstdc++) stay silent when a returned std::expected is dropped, unless the function is \[\[nodiscard\]\]. .value() throws bad\_expected\_access. | RT+ | [cppreference: std::expected](https://en.cppreference.com/w/cpp/utility/expected); [Renwick et al., CC'19](https://research-repository.st-andrews.ac.uk/bitstream/handle/10023/24323/Renwick_2019_PICCC_Low_cost_deterministic_C_exceptions_for_embedded_systems_AAM.pdf); Core Guidelines E.25, E.27, E.28 |
| AR-19 | Must | Stroke the hardware watchdog only from the health monitor, and only while every task that a safety function needs answers within its limits. For any other task, run its own reaction (restart, isolate or report) and keep stroking. | A hung health monitor or a hung safety task then forces a hardware reset instead of hiding behind a timer interrupt that keeps stroking. A hung comfort function does not reset the whole controller. | RT+ | [F´ Health component design](https://fprime.jpl.nasa.gov/devel/Svc/Health/docs/sdd/) |

### Types, units and fixed-capacity containers

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| AR-20 | Should | Wrap physical scalars in strong types with explicit conversion both ways. Opt into arithmetic per type, and give handles and IDs no arithmetic at all. | A plain alias such as `using meter = int` lets swapped arguments compile. | RT+ | [foonathan: strong typedefs](https://foonathan.net/2016/10/strong-typedefs/); [Embedded Artistry: type\_safe](https://embeddedartistry.com/blog/2018/5/24/improve-type-safety-in-your-c-program-with-the-typesafe-library) |
| AR-21 | Optional | Model absolute values (timestamps, positions, temperatures) as points and differences as quantities. Point + point and points from different origins must not compile. | This catches errors in time arithmetic and sensor offsets at compile time, at zero runtime cost. | RT+ | [mp-units: affine space](https://mpusz.github.io/mp-units/HEAD/users_guide/framework_basics/the_affine_space/) |
| AR-22 | Optional | Use integer wrappers that block implicit narrowing and signed/unsigned promotion in control code. | These conversions are a large share of MISRA findings. The type then enforces the rule instead of a reviewer. | RT+ | [Embedded Artistry: type\_safe](https://embeddedartistry.com/blog/2018/5/24/improve-type-safety-in-your-c-program-with-the-typesafe-library) |

```cpp
// Strong units with affine points (illustrative, not the mp-units API)
template <class Tag, class Rep> struct Qty {     // a difference
  Rep v;
  constexpr explicit Qty(Rep x) : v{x} {}
  friend constexpr Qty operator+(Qty a, Qty b) { return Qty{a.v + b.v}; }
};
template <class Tag, class Rep> struct Point {   // an absolute value
  using Diff = Qty<Tag, Rep>;
  Rep v;
  constexpr explicit Point(Rep x) : v{x} {}
  friend constexpr Diff operator-(Point a, Point b) {
    return Diff{a.v - b.v};
  }
  friend constexpr Point operator+(Point p, Diff d) {
    return Point{p.v + d.v};
  }
};                                               // no Point + Point
using Ticks = Qty<struct TimeTag, std::int64_t>;
using Stamp = Point<struct TimeTag, std::int64_t>;

// Error flow without exceptions. std::expected is C++23;
// under C++17, use your reviewed copy of it (AR-16).
enum class Err : std::uint8_t { SensorStale, OutOfRange };
[[nodiscard]] std::expected<Raw, Err>  read_sensor() noexcept;
[[nodiscard]] std::expected<Meas, Err> validate(Raw) noexcept;

void step() noexcept {
  const auto r = read_sensor().and_then(validate).transform(filter);
  if (r) {
    ctrl.update(*r);          // never r.value()
    badCycles = 0;
  } else if (badCycles < kHoldCycles) {
    ++badCycles;
    ctrl.hold();              // last command, for a limited time (IN-03)
  } else {
    ctrl.fallback();          // the reaction for this function (MO-03)
  }
  if (!r) { health.report(r.error()); }   // after the outputs (CL-01)
}
```

## 14. Robustness rules and verification

The S-rules make code analysable and robust. The V-rules collect the evidence that it is real-time safe and correct. Short source keys: [Power of 10](https://spinroot.com/gerard/pdf/P10.pdf) (Holzmann); [JPL C standard](https://yurichev.com/mirrors/C/JPL_Coding_Standard_C.pdf) (D-60411, unofficial mirror); [AUTOSAR C++14 R17-03](https://www.autosar.org/fileadmin/standards/R17-03_R1.1.0/AP/AUTOSAR_RS_CPP14Guidelines.pdf); [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines) (CG); [SEI CERT C++](https://cmu-sei.github.io/secure-coding-standards/sei-cert-cpp-coding-standard); [ESA BSSC(2000)1](https://everyspec.com/ESA/download.php?spec=BSSC_2000-1_I1_2000.029384.pdf); [F´ code style](https://keck-in-space.github.io/fprime/UsersGuide/dev/code-style) (mirror). Rule numbers were read from these texts. MISRA C++:2023 numbers were checked against the public CodeQL rule list.

### Control flow and analysability

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| S-01 | Must | Ban goto, setjmp/longjmp and direct or indirect recursion. | An acyclic call graph lets tools bound stack depth and prove termination. | RT+ | Power of 10 R1; JPL R4, R11; AUTOSAR A7-5-2, A6-6-1; CERT ERR52-CPP |
| S-02 | Must | Give every loop a statically provable upper bound. Where the count varies (walking a list), add a max-iteration counter that asserts and returns an error. Allow one annotated non-terminating loop per task. | WCET tools and reviewers need the bound. A corrupted list must not hang the task. | RT+ | Power of 10 R2; JPL R3 |
| S-03 | Should | Give each for-loop one integer loop counter that the body does not modify. | This makes the bound trivially provable. | RT+ | AUTOSAR A6-5-2 |
| S-04 | Should | Avoid non-constant function pointers. Where you need callbacks, document the full set of possible targets. | Function pointers defeat call-graph analysis for recursion, stack depth and WCET. | RT+ | Power of 10 R9; JPL R29 |
| S-05 | Should | Write well-formed branches: every non-empty switch clause ends in break, default is last, every if/else-if chain ends in else, and "cannot happen" branches run diagnostic code. | Reaching an unexpected state becomes detectable at runtime instead of falling through silently. | RT+ | AUTOSAR M6-4-2, M6-4-3, M6-4-5, M6-4-6; BSSC |
| S-06 | Should | Set code-metric limits and enforce them in CI, for example about 60 lines per function, at most 6 parameters and a cyclomatic complexity of 15. | Each function stays checkable as a unit by a reviewer and a tool. NASA requires a complexity of 15 or lower for safety-critical components unless it is waived. | RT+ | Power of 10 R4; JPL R25; AUTOSAR A1-4-1; [NPR 7150.2D §3.7.5](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3) |
| S-07 | Should | Remove unreachable code, dead code, infeasible paths and unused variables and parameters. | They break structural coverage and hide logic errors. | RT+ | AUTOSAR M0-1-1, M0-1-2, M0-1-3, M0-1-9 |
| S-08 | Should | Limit the preprocessor to includes, include guards and simple macros. No token pasting, variadic or recursive macros. Keep conditional compilation to a minimum. | Ten conditional directives can mean up to 2^10 code variants to test. | RT+ | Power of 10 R8; JPL R20–R23; AUTOSAR A16-0-1 |
| S-09 | Must | Do not depend on undefined or unspecified behaviour, including evaluation order. Keep Boolean conditions free of side effects. | Results may change with compiler version or optimisation level. | RT+ | JPL R1, R18, R19; CERT EXP50-CPP |
| S-10 | Should | Use no C variadic functions, and wrap the C library behind your own interface. | Variadic functions do not check the types of their arguments, and many C functions report an error only through errno. | RT+ | CERT DCL50-CPP; AUTOSAR A8-4-1 |

### Error handling, assertions and fault response

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| S-11 | Must | Check every return value and error indicator. Discard one only with an explicit (void) cast and a comment. Mark functions \[\[nodiscard\]\] so that the compiler enforces this (AR-16). | An unchecked error is a latent failure. | RT+ | Power of 10 R7; JPL R14; AUTOSAR M0-3-2 |
| S-13 | Should | Validate parameters at the entry of every function called from more than one task. Prefer total functions that handle every possible input. | Inputs crossing a task boundary are the most likely to be wrong. | RT+ | JPL R15 |
| S-15 | Should | Make destructors, deallocation, move operations and swap noexcept and unable to fail. | A throwing destructor during unwinding calls std::terminate. | RT+ | AUTOSAR A15-5-1; CG E.16; CERT DCL57-CPP |
| S-16 | Must | Route unrecoverable errors and failed library checks to one project fault handler. It first puts the outputs into the state defined for that function (MO-03), then stores a fixed-size snapshot, then degrades, stops or restarts. A failed library check does not call this handler by itself. Connect std::set\_terminate, SIGABRT, SIGILL and SIGTRAP to it, or on bare metal abort() and the CPU’s fault exceptions, and test the path with a planted out-of-range access. Never compile checks out silently. | The outputs come first because the log is worth nothing if the actuator keeps its last command. A failed check ends the whole process, so keep functions that may stop without harm in another process or partition. Stopping is not always safe, and standards disagree (AUTOSAR A15-5-2 and CERT ERR50-CPP forbid abort and terminate; CG E.26 recommends failing fast), so document the choice in the safety concept. | RT+ | AUTOSAR A15-5-2; CERT ERR50-CPP; CG E.26; [ETL error handler](https://www.etlcpp.com/docs/utilities/error-handler/) |
| S-20 | Should | Debug and diagnostic code must not change system state. | Otherwise adding or removing instrumentation changes behaviour. | RT+ | BSSC |

### Types, initialisation and lifetime

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| S-24 | Should | Never hold a value in an enum that is not one of its enumerators. Give explicit values to all enumerators or to none. | A switch over an enum assumes the value is valid. | RT+ | AUTOSAR A7-2-1; CERT INT50-CPP |
| S-25 | Optional | Keep bit-fields out of hot data: use explicit masks on fixed-width unsigned types. Where you do use them, make them unsigned or enum-typed. | Bit-fields need extra shift and mask instructions; Slotin measured about 6.5 ns against 4 ns. Neighbouring bit-fields also share one memory location, so concurrent writes are a data race (C-01). | RT+ | AUTOSAR A9-6-2, M9-6-4; MISRA C++:2023 12.2.1 to 12.2.3; CERT CON52-CPP; [Slotin, Alignment](https://en.algorithmica.org/hpc/cpu-cache/alignment/); [Fog §7.2](https://www.agner.org/optimize/optimizing_cpp.pdf) |
| S-26 | Should | Use named casts only: no C-style casts, and never cast away const. For dynamic\_cast, see L-03. | Every conversion is then visible and greppable. | RT+ | CG ES.48 to ES.50; F´ code style |
| S-27 | Must | Initialise every object, and have constructors initialise every member and base class. Do not rely on the compiler to fill in what you left out. | Reading an uninitialised variable is undefined behaviour up to C++23. The C++26 draft gives such a read a fixed erroneous value, but it is still a bug. GCC 15 stayed silent on a conditionally initialised local in our test, so run clang-tidy as well. | RT+ | CG ES.20; AUTOSAR A12-1-1; [P2795R5](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2024/p2795r5.html); MISRA C++:2023 11.6.1, 11.6.2, 15.1.4 |
| S-28 | Should | Avoid complex or cross-file static initialisation, and static initialisers that can throw. Never read a moved-from object. | Static initialisation order is unspecified, and its failures happen before main. | RT+ | CG I.22; CERT DCL56-CPP, ERR58-CPP, EXP63-CPP |
| S-29 | Should | Prefer std::array to C arrays. Pass buffers as std::span (C++20) or, under C++17, as your own type that holds a pointer and a size. | The size travels with the data, so the hardened library (B-08) can check every index. | RT+ | AUTOSAR A18-1-1; MISRA C++:2023 11.3.1 |

### Tasks and protection

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| S-31 | Must | Never synchronise tasks with delays or sleeps. | JPL lists this as a cause of race conditions on spacecraft. | RT+ | JPL R7 |
| S-32 | If used | Where locks remain: one documented acquisition order, RAII lock and unlock in the same function, no calls to unknown code under a lock, and condition-variable waits only with a predicate. | This prevents deadlock and lost wake-ups. | RT+ | JPL R9; CERT CON53-CPP, CON54-CPP; CG CP.20 to CP.22, CP.42 |
| S-34 | Should | Use the MPU or MMU to keep tasks out of each other’s memory, and put a guard region below every stack. Give each stack a fixed size and declare it with the RTOS’s own macro. Fill it with a known pattern, let the health task check the headroom, and keep the high-water marks from the integration tests as release evidence. | A guard region traps the first stray write. Software overflow checks can miss an overflow between two context switches, and their hook cannot recover. Without an MPU the pattern check is all you have: shrinking headroom shows the problem before anything is corrupted. | RT+ | JPL R10; [Zephyr threads](https://docs.zephyrproject.org/latest/kernel/services/threads/index.html); [FreeRTOS Kernel Book ch. 13](https://github.com/FreeRTOS/FreeRTOS-Kernel-Book/blob/main/ch13.md); [PX4 architecture](https://docs.px4.io/main/en/concept/architecture.html) |

### Verifying real-time safety

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| V-01 | Should | Mark RT entry points noexcept \[\[clang::nonblocking\]\], in that order, and build with -Werror=function-effects and -Werror=perf-constraint-implies-noexcept. Mark your own slow functions \[\[clang::blocking\]\], and wrap audited exceptions in one reviewed macro. If you ship with GCC, run a separate Clang build just for this analysis. | Clang flags allocation, locks, throw, thread\_local, function statics and calls to unannotated functions at compile time. Both warnings are off by default, and GCC has no equivalent. In our test on Clang 21 it caught push\_back, mutex lock and unlock, new and delete. Clang 22 and 23 closed gaps in the analysis, so use a current version. | RT+ | [Clang: function effect analysis](https://clang.llvm.org/docs/FunctionEffectAnalysis.html) |
| V-02 | Should | Run unit and integration tests in an -fsanitize=realtime build (RTSan, Clang 20 or later), and HIL tests too where the target runs Linux. RTSan exists only for Linux and macOS. Disable it only in audited scopes. | RTSan catches malloc, free, mutex locks and similar calls made from nonblocking code at runtime, including inside third-party code. Like TO-01, it is not a timing run. | RT+ | [Clang: RealtimeSanitizer](https://clang.llvm.org/docs/RealtimeSanitizer.html) |
| V-03 | If used | Record getrusage page-fault counts before and after the RT section in tests, and fail the test if they increased. | This is a cheap, automatic check that M-rules on pre-faulting really hold. | RT+ | [ROS 2: real-time background](https://design.ros2.org/articles/realtime_background.html) |
| V-04 | If used | Qualify each platform with cyclictest or rtla timerlat (locked memory, absolute timers, high priority, histogram) for many minutes under deliberate worst-case load. Use --default-system so cyclictest does not hide C-state problems, and control SMIs, turbo, hyperthreading and frequency scaling first. Repeat the test after every kernel, BSP or boot-parameter change, with a limit that fails the job. | Without --default-system, cyclictest disables C-states itself and the result is too good. Rare spikes, some as infrequent as once a minute, show up only under load and over time. rtla timerlat hist -T returns exit code 2 when the limit is exceeded, so a CI job can use it directly. | RT+ | [cyclictest(8)](https://man.archlinux.org/man/cyclictest.8); [LinuxCNC latency test](https://linuxcnc.org/docs/html/install/latency-test.html); [rtla timerlat hist](https://docs.kernel.org/tools/rtla/rtla-timerlat-hist.html) |
| V-05 | Should | If a static analyser has a model of your processor, get a sound WCET bound from the binary with it. If none has, use V-06 and add a margin. Design so that the analysis works: bounded loops, no recursion, known targets of indirect calls. | Measurement shows what happened. Static analysis bounds what can happen. S-01, S-02 and S-04 make it tractable. | RT+ | [AbsInt aiT](https://www.absint.com/ait/) |
| V-06 | Should | Cross-check with hybrid on-target timing. Adjust test data until the observed worst path matches the predicted worst path, and instrument task boundaries only. | This is how the gap between measured and predicted WCET becomes an argument instead of a guess. | RT+ | [RapiTime](https://www.rapitasystems.com/products/rapitime) |
| V-07 | Must | Run the selected static-analysis checks on every merge request, treat compiler warnings as errors, and block the merge on findings in new or changed code. Freeze old findings in a baseline that may only shrink. Rewrite code that confuses a tool instead of suppressing the warning. | At Facebook, more than 70% of the findings shown in code review were fixed. The same analyser run as a nightly batch got almost none fixed. | RT+ | [Distefano et al., CACM 2019](https://6826.csail.mit.edu/2020/papers/facebook-infer-cacm.pdf); [Sadowski et al., CACM 2018](https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf); Power of 10 R10; JPL R2; [CodeChecker baselines](https://raw.githubusercontent.com/Ericsson/codechecker/master/docs/usage.md) |

### Coverage, testing and compliance

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| V-08 | If used | At DO-178C Level A, plan source-to-object traceability early. Analyse code the compiler adds (inlined code, template instantiations, implicit destructors, exception tables). | Object-code coverage is not a drop-in replacement for source MC/DC (CAST-12). | RT+ | [Rapita: object code coverage](https://www.rapitasystems.com/blog/does-do-178c-require-object-code-structural-coverage) |
| V-09 | Should | Classify every coverage gap: missing requirement, missing test, dead code (remove it), deactivated code (justify it), defensive code, infeasible MC/DC combination, or compiler artefact. | Each class needs a different resolution. Compiler-generated exception handlers are a known hard-to-cover case. | RT+ | [Rapita: Seven roadblocks to structural coverage](https://rapitasystems.com/files/MC-WP-007%20Seven%20roadblocks%20to%20structural%20coverage_4.pdf) |
| V-10 | Should | For defensive code that normal tests cannot reach, review it and force the failure once, for example by changing a variable in the debugger. | It shows that the branch works when it is needed. | RT+ | [Rapita: Seven roadblocks](https://rapitasystems.com/files/MC-WP-007%20Seven%20roadblocks%20to%20structural%20coverage_4.pdf) |
| V-11 | Should | Move through MIL, SIL, HIL and the physical system, reusing stimulus and models, and trace each requirement to its results automatically. Qualify test tools by their impact and the chance an error is detected. | The same tests at each level make results comparable and traceable. | RT+ | [NI: embedded software testing](https://ni.com/en/solutions/transportation/best-practices-for-embedded-software-testing-of-safety-compliant.html) |
| V-12 | Must | Test every safety mechanism by injecting the fault it must catch. Check the detection, the reaction, the time against MO-11, and that there are no false alarms. At ASIL C and D and at DAL A and B, inject at three levels: corrupted variables and registers in unit tests, late or out-of-range interface data in integration tests, and delayed or corrupted bus frames in system tests. | Fault handling that was never exercised cannot be trusted. Fault injection is strongly recommended at ASIL D. | RT+ | [Embitel: fault injection](https://www.embitel.com/blog/embedded-blog/fault-injection-testing-of-safety-critical-automotive-software) |
| V-13 | Must | Enforce one published language subset with formal deviations. New code uses MISRA C++:2023 with Technical Corrigendum 1; existing code may stay on AUTOSAR C++14 or JSF. Per project, keep an enforcement plan, a recategorisation plan, a compliance summary and deviation records. Write a permit in advance for each recurring case. Every deviation names an approver outside the project team and expires at the next release. Saving time is not a valid reason. | Mandatory rules allow no deviation and Required rules need a formal one. A permit approves a recurring case once, which keeps the paperwork small. This guide itself needs four permits: features newer than C++17 (rule 4.1.1), kernel objects at file scope (6.7.2), inline assembly (10.4.1) and memcpy in the one conversion helper (24.5.2). Tools check undecidable rules only in part, so back those with review evidence. | RT+ | [Parasoft: MISRA C++:2023 guide](https://parasoft.com/blog/misra-cpp-2023-guide/); [MISRA Compliance:2020](https://misra.org.uk/app/uploads/2021/06/MISRA-Compliance-2020.pdf); [MISRA C++:2023 TC1](https://misra.org.uk/misra-c2023-tc-update/) |
| V-14 | Should | Before release, run a sound static analyser such as Astrée on the safety-critical components, and resolve or justify every alarm that remains. | A sound analyser reports every possible runtime error of the kinds it covers, such as overflow, division by zero and data races, at the price of some false alarms. The fast checks in V-07 make no such promise. | QA | [AbsInt Astrée](https://www.absint.com/astree/index.htm) |
| V-15 | Must | Boot every release candidate on each supported board. Read the firmware hash back first and refuse to test a mismatch. Give every step a timeout that fails by name. | PX4 tests on real boards because its CI builds every target but boots none of them. Without the hash check, a test can pass on the wrong build. | QA | [PX4 bench testing](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/docs/en/test_and_ci/bench_testing.md) |
| V-16 | Should | Run mutation tests on the changed lines of safety-critical code: plant small faults automatically, and add a test for every one that goes unnoticed. | Coverage shows that code ran, not that a test would notice a fault. On one nuclear controller’s firmware, a test suite with full branch coverage missed 8% of the planted faults. Google keeps the cost low by mutating only changed lines. | QA | [Delgado-Pérez et al., 2018](https://eprints.whiterose.ac.uk/134236/1/MutationTestingNuclear.pdf); [Petrović et al., TSE 2021](https://homes.cs.washington.edu/~rjust/publ/practical_mutation_testing_tse_2021.pdf); [opendbc mutation tests](https://raw.githubusercontent.com/commaai/opendbc/master/opendbc/safety/tests/mutation.py) |
| V-17 | Must | Do a written impact analysis for every change: which components, parameters, operating conditions and product variants can it affect? Verify all of those again, and record why the others are not affected. List every protection the change removes. Reusing a component in a new environment counts as a change. | This was missing in 14 of the 36 incidents. Ariane 5 reused Ariane 4 code without testing it on the new trajectory. GM’s 2024 brake fix did not cover some performance all-wheel-drive versions, which had to be recalled in 2026. | QA | [Ariane 501 inquiry (mirror)](https://www.di.unito.it/~damiani/ariane5rep.html); [GM recall 26V-717](https://static.nhtsa.gov/odi/rcl/2026/RCLRPT-26V717-3733.pdf) |
| V-18 | Must | Track every unexplained reset, overrun or anomaly as a defect with an owner until its cause is known. Save a snapshot of the fault before any reset. | In 11 of the 36 incidents, early warnings were not followed up or the evidence was lost. Tracing left in the Mars Pathfinder flight software let the team reproduce its resets in under 18 hours. | QA | [Reeves: Mars Pathfinder (mirror)](https://www.cs.unc.edu/~anderson/teach/comp790/papers/mars_pathfinder_long_version.html) |
| V-19 | Must | Before release, run one uninterrupted end-to-end test of the exact configuration you deliver, ground tools and version combinations included, on the highest-level rig you control. If someone else integrates the vehicle, agree in writing who runs the vehicle test. Prove every sign with a sensor-to-actuator polarity test, and repeat it after any change to wiring, mounting or sign handling. | In 17 of the 36 incidents, testing missed the real operating conditions. Mars Climate Orbiter was lost because a ground file held thruster data in English instead of metric units, and no end-to-end test caught it. | QA | [NASA: Mars Climate Orbiter board](https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf); [NESC GN&C best practices](https://ntrs.nasa.gov/api/citations/20080008493/downloads/20080008493.pdf) |
| V-20 | Must | Put parameter, configuration and content files under the same review, version control and tests as code, and test each file in the software that reads it. | CrowdStrike’s 2024 outage came from a content file: it used a 21st input that the code did not supply, and the tests had only a wildcard there. Japan’s Hitomi satellite broke up after wrong thruster parameters were uploaded without the planned simulation check. | QA | [CrowdStrike root cause analysis](https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf); [JAXA: Hitomi report (Japanese)](https://www.jaxa.jp/press/2016/06/files/20160614_hitomi_01_j.pdf) |
| V-21 | If used | Never edit model-generated code by hand. Version the model, the generator and its settings together, regenerate in CI and compare, and apply the same tests and static analysis as to handwritten code. | A hand edit is lost at the next generation, and the model no longer describes the product. NASA’s handbook recommends changing the model and generating again. | QA | [NASA SWEHB 8.11](https://swehb.nasa.gov/display/SWEHBVD/8.11+-+Auto-Generated+Code) |
| V-22 | Must | Derive the tests from the requirements and trace them in both directions: every requirement has a test, and every test names its requirement. Measure structural coverage with these tests: branch coverage for all real-time code, MC/DC at ASIL D and DAL A. Explain every gap (V-09). | Tests that are written from the code repeat its misunderstandings. A requirement without a test is unverified, and code that no requirement-based test reaches is either untested or unwanted. NASA requires both the tracing and, for safety-critical software, full MC/DC coverage. | QA | [NPR 7150.2D ch. 3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3); [ch. 4](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter4) |

## 15. Lessons from open-source flight, RTOS and automotive codebases

These rules come from how real codebases do it: their developer docs and, where noted, their source. Each one names the project, so you can open the code and see the pattern in context. Rules already covered in chapters 12–14 are not repeated; where a project adds detail to an existing rule, the row points to it.

### 15.1 Flight software (PX4, ArduPilot, NASA cFS and F´, Basilisk, Copilot)

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| FS-01 | Must | Give every value that feeds control a known age: a capture timestamp, or the reception time plus the known bus delay and a message counter. Document the unit of every field. | Consumers can check data age, and logs stay interpretable. PX4 requires a uint64 timestamp in every uORB message. | RT+ | [PX4 uORB](https://docs.px4.io/main/en/middleware/uorb.html) |
| FS-02 | Should | Make latest-value (depth 1, overwrite, read without consuming) the default for control and safety data. Add a queue, with a power-of-two depth, only for messages that must not be lost. | Control loops want the newest sample, not a backlog. A queue only helps if consumers keep up. Kopetz advises against event channels for time-critical and safety-critical functions. | RT+ | [PX4 uORB](https://docs.px4.io/main/en/middleware/uorb.html); [Kopetz & Bauer, The Time-Triggered Architecture](https://softwareresearch.net/fileadmin/user_upload/Teaching/SS03/ESC_kopetz_TTA.pdf) |
| FS-03 | Should | Monitor publish rate and lost messages per topic at runtime. | A queue that is too small, or a slow subscriber, shows up in the field instead of being guessed at. | QA | [PX4 uORB](https://docs.px4.io/main/en/middleware/uorb.html) |
| FS-04 | Should | Rename a message when its meaning or units change, mark removed fields deprecated, and version messages that cross software versions. | Logs and peer nodes otherwise misread data silently. | QA | [PX4 uORB](https://docs.px4.io/main/en/middleware/uorb.html) |
| FS-06 | Optional | Send large payloads zero-copy: loan a buffer, write in place, send, and treat the pointer as invalid afterwards. Cap the number of outstanding loans per publisher. | No copy on the hot path, and a clear ownership hand-over that a reviewer can check. | RT+ | [cFE Application Developer's Guide §6.8](https://github.com/nasa/cFE/blob/main/docs/cFE%20Application%20Developers%20Guide.md); [iceoryx2](https://github.com/eclipse-iceoryx/iceoryx2) |
| FS-08 | Should | Copy each input message into a local buffer once per step, and use only that copy for the whole cycle. Check that required inputs are connected and have been written before using them. | The step works on one consistent snapshot, and a missing or never-published input is caught at start-up. | RT+ | [Basilisk C++ messages](https://avslab.github.io/basilisk/Learn/makingModules/cppModules/cppModules-2.html); [AUTOSAR SWS Execution Management](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_ExecutionManagement.pdf) |
| FS-09 | Should | Declare a worst-case budget in microseconds for every periodic task in a static table. Skip a task whose budget does not fit the time left in the frame, and never cut it off partway through. | The main loop never overruns because of low-priority work. ArduPilot's scheduler does exactly this, with table order as priority. | RT+ | [AP\_Scheduler.cpp](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_Scheduler/AP_Scheduler.cpp); [ArduPilot threading](https://ardupilot.org/dev/docs/learning-ardupilot-threading.html) |
| FS-11 | Optional | Choose the loop trigger on purpose: a timer by default (LP-02), the sensor sample where sample-to-actuation latency must stay constant, or LET (AU-01) where several cores or rates exchange data. Give a sensor-driven loop a timeout, so it keeps running when the sensor stops. | ArduPilot drives its main loop from the sensor sample, so control stays phase-locked to the data. Without a timeout such a loop stops with the sensor. The choice rule and the timeout are our addition. | RT+ | [ArduPilot threading](https://ardupilot.org/dev/docs/learning-ardupilot-threading.html) |
| FS-13 | Should | Drive rate groups from one reliable tick at a common multiple of all rates. Give the thread that releases a rate group a higher priority than the components it triggers. Stagger work in the cycle with per-task offsets. | Every rate derives from one time base, and offsets spread the load across the cycle. | RT+ | [F´ rate groups](https://fprime.jpl.nasa.gov/devel/docs/user-manual/design-patterns/rate-group/); [Paparazzi modules](https://wiki.paparazziuav.org/wiki/Modules) |
| FS-14 | If used | Keep cooperative work-queue items non-blocking (no sleep, poll or blocking I/O) and move heavy computation to its own task. | One blocking item stalls every other item on that queue. | RT+ | [PX4 architecture](https://docs.px4.io/main/en/concept/architecture.html) |
| FS-16 | Should | Never look a parameter up by name inside the loop. Cache values in typed members and refresh them only when a parameter-update event arrives. | Name lookup is expensive and its cost varies. PX4 calls param\_find() expensive for this reason. | RT+ | [PX4 parameters](https://docs.px4.io/main/en/advanced/parameters_and_configurations.html) |
| FS-17 | Should | Compile metadata (unit, minimum, maximum, default) into the image for every parameter, and mark parameters that need a reboot to take effect. | Out-of-range uploads are rejected automatically, and nobody changes a parameter live that cannot be applied live. | QA | [PX4 parameters](https://docs.px4.io/main/en/advanced/parameters_and_configurations.html) |
| FS-18 | If used | Load new configuration tables into an inactive buffer and validate them. Let the application switch to the new table at a fixed point in its cycle. | An update cannot tear a table mid-cycle, and an invalid table is never used. | RT+ | [cFE Application Developer's Guide §8](https://github.com/nasa/cFE/blob/main/docs/cFE%20Application%20Developers%20Guide.md) |
| FS-19 | If used | Validate an uploaded command sequence (CRC, every opcode against the current build, argument sizes) before loading it, and abort on the first failed command. | A sequence built for another software version fails at load time, not in flight. | QA | [F´ sequencing](https://fprime.jpl.nasa.gov/latest/docs/reference/system-functional/sequencing/) |
| FS-20 | Should | Application code calls only framework and OS-abstraction APIs. All board-specific code sits behind a HAL, so the same code builds for software-in-the-loop. Keep telemetry layouts free of endianness assumptions. | The same source runs on target and in simulation, and porting touches one layer. | QA | [cFE Application Developer's Guide §4](https://github.com/nasa/cFE/blob/main/docs/cFE%20Application%20Developers%20Guide.md); [ArduPilot example sketches](https://ardupilot.org/dev/docs/learning-ardupilot-the-example-sketches.html) |
| FS-21 | Optional | Name physical variables with frame and unit suffixes (for example \_m, \_rads) where strong types are not used, and build with -fsingle-precision-constant on single-precision FPUs. | Unit mix-ups stay visible in review. Unintended double-precision maths on a single-precision FPU is slow. | RT+ | [ArduPilot style guide](https://ardupilot.org/dev/docs/style-guide.html) |
| FS-22 | Should | Give every event a numeric ID that is unique per application and readable without its text, plus a severity and a throttle or filter. Give telemetry channels limits (yellow and red). | Ground tools can parse events without the format strings, and an event storm cannot flood the downlink or the CPU. | RT+ | [cFE Application Developer's Guide §7](https://github.com/nasa/cFE/blob/main/docs/cFE%20Application%20Developers%20Guide.md); [FPP User's Guide](https://nasa.github.io/fpp/fpp-users-guide.html) |
| FS-23 | Optional | Bracket each application's main-loop work with performance-log entry and exit markers. | This gives per-application timelines on target without a profiler. | QA | [cFE Application Developer's Guide §5.13](https://github.com/nasa/cFE/blob/main/docs/cFE%20Application%20Developers%20Guide.md) |
| FS-24 | Should | Run the logger asynchronously with a rate cap per topic. Size its buffer for the storage device's worst write and sync latency, not its average, and treat log dropouts as defects. | Missing log data makes any later anomaly impossible to analyse. | RT+ | [PX4 logging](https://docs.px4.io/main/en/dev_log/logging.html) |
| FS-25 | Should | Run flight code and simulator in lockstep, so simulated time drives the scheduler. | Runs become repeatable and can go faster than real time, which enables Monte Carlo campaigns and stepping through failures. | QA | [PX4 simulation](https://docs.px4.io/main/en/simulation/); [Basilisk](https://avslab.github.io/basilisk/) |
| FS-26 | Must | Run a short closed-loop simulation of the product on every merge and the full suite nightly. Fuzz all parsers in CI. Run the tests in separate sanitizer builds with no findings: ASan with UBSan, TSan, and MemorySanitizer or Valgrind for uninitialised reads. | Integration regressions and parser bugs are caught before hardware tests. PX4 runs each functional test in its own process because framework state does not fully reset. MemorySanitizer needs every library instrumented, and a build without -ftrivial-auto-var-init=zero, which would hide the faults it looks for. | QA | [ArduPilot autotest](https://ardupilot.org/dev/docs/the-ardupilot-autotest-framework.html); [PX4 fuzz tests](https://docs.px4.io/main/en/test_and_ci/fuzz_tests.html); [PX4 unit tests](https://docs.px4.io/main/en/test_and_ci/unit_tests.html); [Clang: MemorySanitizer](https://clang.llvm.org/docs/MemorySanitizer.html) |
| FS-27 | Optional | Generate component base classes, the ground dictionary, serialisation code and the unit-test harness from one interface model, and check the model in CI. | Interfaces, dictionaries and tests cannot drift apart. ESA TASTE takes the same approach and generates heap-free encoders and decoders. | QA | [FPP User's Guide](https://nasa.github.io/fpp/fpp-users-guide.html); [TASTE](https://taste.tools/) |
| FS-28 | Optional | Write safety properties in a stream specification language and generate constant-time, constant-memory runtime monitors fed from bus data. Route violations to the fault handler. | Monitors are derived from the specification, not hand-written, and their cost is known. | RT+ | [Copilot](https://github.com/Copilot-Language/copilot); [Ogma](https://github.com/nasa/ogma) |
| FS-29 | Should | Check that each sensor's timestamps are continuous, so one dropped frame cannot shift every later timestamp. Keep enough control margin to tolerate timing error. | On Ingenuity's sixth flight, one lost camera frame mis-stamped every later frame and caused oscillations of more than 20°. The rule is our reading of the incident. | RT+ | [NASA: Ingenuity's sixth flight](https://science.nasa.gov/blog/surviving-an-in-flight-anomaly-what-happened-on-ingenuitys-sixth-flight/) |

### 15.2 RTOS, RT middleware and robot control (Zephyr, FreeRTOS, RTEMS, seL4, iceoryx, ros2\_control, Orocos, EtherCAT)

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| RO-01 | Should | Define every RT kernel object (thread, stack, semaphore, queue) statically at file scope, never at runtime. | Zephyr builds a perfect-hash table of static objects at build time, so kernel checks take constant time. Dynamic objects need a runtime tree and reference counting. MISRA C++:2023 rule 6.7.2 forbids global variables, so these objects need a permit (V-13). | RT+ | [Zephyr kernel objects](https://docs.zephyrproject.org/latest/kernel/usermode/kernelobjects.html) |
| RO-04 | Should | Mark threads whose death must stop the system as essential, so their exit is a fatal error. | The system fails stop instead of silently losing a control task. | RT+ | [Zephyr threads](https://docs.zephyrproject.org/latest/kernel/services/threads/index.html) |
| RO-05 | If used | Keep every ISR that calls RTOS APIs at or below the RTOS's maximum syscall priority. On Cortex-M, a higher number means a lower priority. | Getting this wrong breaks critical sections intermittently. FreeRTOS calls it the most common support issue. | RT+ | [FreeRTOS Kernel Book ch. 13](https://github.com/FreeRTOS/FreeRTOS-Kernel-Book/blob/main/ch13.md) |
| RO-06 | Should | Give each component its own build-time memory partition, and share data only through partitions listed in both domains. Use a heap per domain, if any, instead of one global pool. | One component cannot corrupt or starve another. The number of partitions is limited by free MPU regions, so plan them early. | RT+ | [Zephyr memory domains](https://docs.zephyrproject.org/latest/kernel/usermode/memory_domain.html) |
| RO-07 | Should | Grant access to kernel objects per object and per thread (least privilege). Avoid grant-to-all. | Each thread can touch only what the design says it needs. | RT+ | [Zephyr kernel objects](https://docs.zephyrproject.org/latest/kernel/usermode/kernelobjects.html) |
| RO-08 | If used | On FreeRTOS-MPU, use 10.6 or later with version 2 of the MPU wrappers, and create all kernel objects and restricted tasks from privileged code before the scheduler starts. | Earlier releases had holes that let an unprivileged task run code with privilege or reach privileged data. Version 2 of the wrappers checks pointers, uses a separate privileged stack and blocks object creation from unprivileged tasks. | RT+ | [FreeRTOS kernel release history](https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/main/History.txt) |
| RO-09 | Should | Separate safety-relevant components from the rest behind narrow interfaces, keep that certified scope small, and make unsafe features (such as general dynamic memory) switchable off in configuration. | Everything inside the scope needs traceability and full statement and branch coverage, so size drives cost. This is Zephyr's safety architecture principle, aimed at IEC 61508 SIL 3. | RT+ | [Zephyr safety overview](https://docs.zephyrproject.org/latest/safety/safety_overview.html) |
| RO-12 | If used | Hold middleware that real-time threads call directly to iceoryx's contribution rules: no heap, no exceptions, noexcept everywhere, errors through expected or optional, and a written justification for every lint suppression. | iceoryx targets ASIL D with AUTOSAR C++14 as its main ruleset and requires MC/DC at its top quality level. It still says the code alone does not make it safe to use. | RT+ | [iceoryx CONTRIBUTING](https://github.com/eclipse-iceoryx/iceoryx/blob/main/CONTRIBUTING.md) |
| RO-13 | If used | Let peers detect dead participants and reclaim their shared-memory resources, without a central daemon on the RT path. | A crashed process must not leak buffers until the next reboot. | RT+ | [iceoryx2 communication model](https://ekxide.github.io/iceoryx2-book/main/fundamentals/communication-model.html) |
| RO-14 | If used | Check whether your hazard analysis needs wait-free rather than lock-free IPC, and budget for it if so. | iceoryx2's open-source algorithms are lock-free only. Lock-free bounds the system's progress, not each thread's. | RT+ | [iceoryx2 shared memory](https://ekxide.github.io/iceoryx2-book/main/fundamentals/shared-memory.html) |
| RO-15 | If used | Where ros2\_control forces a lock on you, use RealtimeThreadSafeBox with try\_get and try\_set on the RT side. Treat a failed try as “no new data” and apply the age limit of IN-03. Avoid the deprecated RealtimeBuffer. In your own code, use the triple buffer from chapter 4 instead. | RealtimeBuffer allocates in its constructor and reset, and its writer polls with sleeps. The box uses a priority-inheritance mutex, so keep it to types whose copy is short and cannot allocate, and count the lock as C-03 requires. | RT+ | [realtime\_tools ThreadSafeBox](https://github.com/ros-controls/realtime_tools/blob/master/realtime_tools/include/realtime_tools/realtime_thread_safe_box.hpp); [realtime\_tools guide](https://control.ros.org/master/doc/realtime_tools/doc/index.html) |
| RO-16 | If used | Publish from RT code through a hand-off: the RT side pushes a fixed-size copy into the queue of C-04, and a non-RT thread polls that queue and does the actual send. | Middleware send paths allocate and lock. The ready-made RealtimePublisher moves the send to another thread too, but its RT side takes a try-lock and notifies a condition variable, which C-03 rules out. | RT+ | [realtime\_tools RealtimePublisher](https://github.com/ros-controls/realtime_tools/blob/master/realtime_tools/include/realtime_tools/realtime_publisher.hpp) |
| RO-19 | Should | Pre-size variable-length port samples before the loop starts, refuse to start if a required port is unconnected, and handle no-data, old-data and new-data reads separately. | Without a pre-sized sample, Orocos makes no real-time guarantee. Old data must not be treated as fresh. | RT+ | [Orocos task context](https://docs.orocos.org/rtt/orocos-task-context.html) |
| RO-20 | If used | When one component calls a service of another, run it in the thread of the component that offers it, not in the caller’s. | Caller-thread operations run at the caller's priority and need locks. | RT+ | [Orocos task context](https://docs.orocos.org/rtt/orocos-task-context.html) |
| RO-21 | Optional | Trace RT loops with lock-free, allocation-free spans exported in a standard format (Perfetto), and back any hand-written lockless RT/non-RT exchange with a model check. | cactus-rt traces its loops this way and has its single-value exchange verified in TLA+. | RT+ | [cactus-rt](https://github.com/cactusdynamics/cactus-rt) |
| RO-22 | If used | On a dual-kernel system (Xenomai 4 / EVL), make RT threads report switches to the in-band kernel, and assert that the switch counter stays flat after the loop starts. | Any in-band call, including malloc inside libc, silently demotes the thread and its timing guarantee. | RT+ | [EVL thread API](https://v4.xenomai.org/core/user-api/thread/) |
| RO-23 | If used | Freeze fieldbus configuration before activation. In the cycle, run only receive, process, check, compute, queue, send. Never call request or release functions from RT context. | IgH EtherCAT marks those calls as blocking or not for RT use. The call order is inferred from the API docs. | RT+ | [IgH EtherCAT API](https://docs.etherlab.org/ethercat/1.6/doxygen/group__ApplicationInterface.html) |
| RO-24 | If used | Act on fresh fieldbus input only when the working counter shows a complete exchange. Treat incomplete or zero exchanges as degraded input. | Partial process data looks like valid data but is not. | RT+ | [IgH EtherCAT API](https://docs.etherlab.org/ethercat/1.6/doxygen/group__ApplicationInterface.html) |
| RO-25 | If used | Feed the master's application time every cycle, queue the distributed-clock drift compensation, and monitor clock synchrony. | Drives only act in sync if their clocks agree. | RT+ | [IgH EtherCAT API](https://docs.etherlab.org/ethercat/1.6/doxygen/group__ApplicationInterface.html) |
| RO-29 | Should | Do not treat a pre-qualified OS package as qualifying your system. Use only the pre-qualified API subset, and qualify OS and application together. | The team behind ESA's RTEMS package says so itself: without memory protection between them, OS and application cannot be qualified separately, and the package is a basis and a guide for the user’s own qualification. | RT+ | [Göbel et al., RTEMS SMP qualification, OBDP 2021](https://zenodo.org/records/5575170) |
| RO-30 | If used | In mixed-criticality designs on seL4 MCS, give each lower-criticality component a budget and period scheduling context, run shared servers on the caller's budget, and register timeout-fault handlers. | Budget enforcement stops an overrunning component from stealing time. | RT+ | [seL4 MCS tutorial](https://docs.sel4.systems/Tutorials/mcs.html) |
| RO-31 | If used | When relying on a verified kernel, state the platform and the proof's assumptions. | seL4's proofs cover specific architectures. Boot code, cache and TLB management, and hardware are assumed correct, DMA must be off or trusted, and MCS and multicore verification are still in progress. | RT+ | [seL4 FAQ](https://sel4.systems/About/FAQ.html) |

### 15.3 Automotive and multicore aerospace (AUTOSAR, openpilot, Apollo, LET, AMC 20-193)

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| AU-01 | Optional | Use Logical Execution Time (LET): latch all inputs at the start of a task's window and publish outputs only at its end. Never read or write shared data mid-job. | Input-to-output timing becomes fixed, whatever the scheduler does inside the window, so the function is independent of scheduling and core mapping. | RT+ | [Dagstuhl Seminar 18092 on LET](https://www.dagstuhl.de/18092) |
| AU-02 | If used | Do inter-core LET copies as explicit memory phases at period boundaries (a top-priority copier or DMA), with LET variables grouped in contiguous blocks. | Memory contention is scheduled away instead of analysed, and one DMA descriptor can move each group. | RT+ | [Pazzaglia et al., DAC 2021](https://retis.santannapisa.it/~d.casini/papers/2021/DAC2021/DAC2021-LET.pdf) |
| AU-03 | If used | Budget the extra data age that LET adds across multi-rate cause-effect chains, and shorten LET intervals only where a chain misses its latency budget. | Plain LET is deterministic but pessimistic about end-to-end latency. | RT+ | [arXiv 2305.02121](https://arxiv.org/abs/2305.02121) (abstract only) |
| AU-04 | If used | Give each cyclic process one place where it waits for the next cycle. That call returns what to do now: register services, discover services, initialise, run or terminate. Treat a cycle overrun as a returned error. | This is AUTOSAR Adaptive's deterministic client. Service discovery stays out of run cycles, and an overrun cannot slip silently. The WCET budget must cover a discovery cycle followed by a run cycle in one period. | RT+ | [AUTOSAR SWS Execution Management R22-11 §7.6](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_ExecutionManagement.pdf) |
| AU-06 | If used | Make parallel workers pure functions of their own data element, correct in any execution order. Take random seeds and the current time only from the framework, frozen per activation. | Redundant replicas then produce bit-identical results, even for particle filters. | RT+ | [AUTOSAR SWS Execution Management](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_ExecutionManagement.pdf) |
| AU-07 | If used | Do not assume method-call order in service-oriented middleware. Enforce ordering explicitly, for example with timestamped messages released after deadline plus latency plus clock error. | The default Adaptive runtime ran each call on a different thread. The same set, add, get sequence gave four different results. | RT+ (adds latency) | [Menard et al., arXiv 1912.01367](https://arxiv.org/pdf/1912.01367) |
| AU-08 | Should | Keep the logical task graph separate from deployment. Set priorities, affinities and policies at integration, and pin the main processing chain to dedicated cores. | You can retune deployment without touching code. Priorities still follow the deadlines (AR-10), not the order of the chain. | RT+ | [Apollo Cyber RT scheduler](https://github.com/ApolloAuto/apollo/blob/master/docs/04_CyberRT/CyberRT_Scheduler_cn.md); [Apex.Grace](https://www.apex.ai/post/communication-and-execution-in-apex-grace-the-hidden-power-behind-high-performance) |
| AU-09 | If used | Protect every safety-relevant message with a counter, a data ID, a CRC and (where the profile has one) a length. | Each covers a failure mode: the counter catches repetition, loss and delay; the data ID catches insertion and misrouting; the data ID with the CRC catches masquerade. | RT+ | [AUTOSAR E2E Protocol R22-11](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_E2EProtocol.pdf) |
| AU-10 | If used | Feed each per-message check result into a windowed state machine (no-data, init, valid, invalid) and use data only in the valid state. Size the windows from the fault-tolerant time interval (FTTI): with nFD = fault detection time ÷ message period, keep WindowSizeValid − MinOkStateValid ≤ nFD and WindowSizeInit − 1 ≤ nFD. | One bad message does not drop the function, and a run of bad ones disables it within the FTTI. The detection time is the FTTI minus the time the system needs to react. | RT+ | [AUTOSAR E2E Protocol](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_E2EProtocol.pdf) |
| AU-12 | Should | Supervise each safety-relevant entity three ways: alive (periodic reports), deadline (minimum and maximum time between two checkpoints) and logical (allowed transitions in a checkpoint graph). Let each component answer health pings on its own thread, with a warning and a fatal threshold. | Each catches a different failure: a hung task, a slow path, and a wrong sequence. | RT+ | [AUTOSAR SWS Platform Health Management](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_PlatformHealthManagement.pdf); [F´ health checking](https://fprime.jpl.nasa.gov/devel/docs/user-manual/design-patterns/health-checking/) |
| AU-13 | Should | Give only alive supervision a failure tolerance. Count a deadline or logical violation as a fault at once, and let MO-03 decide the reaction. | A missed heartbeat can be transient. A wrong sequence or a blown deadline means the logic itself is wrong. | RT+ | [AUTOSAR SWS Platform Health Management](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_PlatformHealthManagement.pdf) |
| AU-14 | Should | Have each process report "running" after init, and kill it if it misses the activation timeout. Recover failures of the supervisor itself (OS, execution or state management) only through an external hardware watchdog. | A supervisor cannot reliably supervise itself. Complements AR-19. | RT+ | [AUTOSAR SWS Platform Health Management](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_PlatformHealthManagement.pdf); [Eclipse S-CORE lifecycle](https://eclipse-score.github.io/score/main/features/index.html) |
| AU-15 | If used | For DDS/ROS 2 heartbeats, set the watchdog's liveliness lease at or above the publisher's (for example a 200 ms heartbeat and a 220 ms lease), and check that the QoS settings are compatible. | Incompatible QoS fails silently: no connection forms, so the watchdog never fires. | RT+ | [ros-safety software\_watchdogs](https://github.com/ros-safety/software_watchdogs) |
| AU-16 | If used | Keep a living register of multicore interference channels (memory, shared cache, interconnect, shared peripherals), and prove under worst-case scenarios that total demand stays below capacity in the final configuration. | Cores that share a cache, DRAM or an interconnect slow each other down even when their applications exchange no data. Required by AMC 20-193. | RT+ | [EASA AMC 20-193](https://easa.europa.eu/sites/default/files/dfu/annex_i_to_ed_decision_2022-001-r_amc_20-193_use_of_multi-core_processors_mcps.pdf); [Slotin, Memory Sharing](https://en.algorithmica.org/hpc/cpu-cache/sharing/) |
| AU-17 | If used | Lock and verify the multicore configuration settings, and decide explicitly whether frequency scaling or core shutdown is allowed on cores running critical code. | Configuration that can change at runtime invalidates the timing evidence. | RT+ | [EASA AMC 20-193](https://easa.europa.eu/sites/default/files/dfu/annex_i_to_ed_decision_2022-001-r_amc_20-193_use_of_multi-core_processors_mcps.pdf); [Rapita on AMC 20-193](https://www.rapitasystems.com/amc-20-193) |
| AU-18 | If used | Measure WCET in isolation only where interference is mitigated by design. Otherwise measure on target with all cores loaded, after characterising the platform with interference generators that stress one channel at a time. | Isolated measurements underestimate multicore WCET. The AMC prefers target testing over simulation. | RT+ | [EASA AMC 20-193](https://easa.europa.eu/sites/default/files/dfu/annex_i_to_ed_decision_2022-001-r_amc_20-193_use_of_multi-core_processors_mcps.pdf); [arXiv 2101.02204](https://arxiv.org/abs/2101.02204) (abstract only) |
| AU-19 | Optional | Regulate per-core memory bandwidth with budgets refilled each period, keeping the sum of guaranteed budgets at or below the measured minimum DRAM service rate. | MemGuard throttles a core that exceeds its budget within a 1 ms period, with about 10 µs overhead. | RT+ | [Yun et al., MemGuard, RTAS 2013](https://www.ittc.ku.edu/~heechul/papers/memguard-rtas13.pdf) |
| AU-20 | Optional | Partition the last-level cache and memory bandwidth (Intel RDT CAT/MBA, Arm MPAM through resctrl) and verify with the occupancy and bandwidth counters. | Partitioning limits cache interference between cores. Bandwidth steps are approximate, and pseudo-locked cache can still be evicted by flushes and C-states. | RT+ | [Kernel: resctrl](https://docs.kernel.org/filesystems/resctrl.html); [Kernel: arm64 MPAM](https://docs.kernel.org/arch/arm64/mpam.html) |
| AU-21 | If used | Make redundant channels replica-deterministic (same inputs, same tick, outputs within a bounded skew), then compare or vote. | Software lockstep is how AUTOSAR reaches higher ASILs on high-performance chips that cannot reach them alone. A shared time base also removes timing-dependent bugs. | RT+ | [AUTOSAR SWS Execution Management](https://www.autosar.org/fileadmin/standards/R22-11/AP/AUTOSAR_SWS_ExecutionManagement.pdf); [Kopetz & Bauer](https://softwareresearch.net/fileadmin/user_upload/Teaching/SS03/ESC_kopetz_TTA.pdf) |
| AU-22 | Optional | Add a safety net that does not depend on the multicore processor (a separate MCU or bus guardian) to contain its failures safely. | A guardian also stops a faulty node from transmitting out of its slot. | RT+ | [EASA AMC 20-193](https://easa.europa.eu/sites/default/files/dfu/annex_i_to_ed_decision_2022-001-r_amc_20-193_use_of_multi-core_processors_mcps.pdf); [Kopetz & Bauer](https://softwareresearch.net/fileadmin/user_upload/Teaching/SS03/ESC_kopetz_TTA.pdf) |
| AU-23 | If used | Gate all actuation through a small, separate safety module. It boots silent, sends only allowlisted messages, enables control on one rising-edge condition, disengages on driver override, stale or corrupted input or sensor mismatch, and refuses to send on hardware faults. | The safety argument then rests on a few hundred reviewable lines, not on the planner. openpilot's panda and opendbc firmware works this way. | RT+ | [openpilot SAFETY.md](https://github.com/commaai/openpilot/blob/master/docs/SAFETY.md); [opendbc safety.h](https://github.com/commaai/opendbc/blob/master/opendbc/safety/safety.h) |
| AU-24 | If used | Enforce actuator limits inside the gatekeeper, independent of the planner: maximum value, rate of change per frame, a driver-override allowance, and a message-rate cap. Derive steering limits from a lateral acceleration and jerk envelope. | A planner bug cannot command more than the envelope allows. openpilot derives its envelope from ISO 11270 and ISO 15622 and checks the gatekeeper with MISRA C, full line coverage, mutation testing and HIL. | RT+ | [openpilot SAFETY.md](https://github.com/commaai/openpilot/blob/master/docs/SAFETY.md); [opendbc lateral.h](https://github.com/commaai/opendbc/blob/master/opendbc/safety/lateral.h); [panda](https://github.com/commaai/panda) |

```cpp
// E2E receive check. The result feeds the windowed state machine in AU-10.
enum class E2EStatus : std::uint8_t {
  NoNewData, Initial, Ok, OkSomeLost, Repeated, WrongSequence, Error
};
struct E2EState { bool synced = false; std::uint32_t last = 0; };

[[nodiscard]] E2EStatus check(const Msg& m, E2EState& s,
                              const E2EConfig& c) noexcept {
  if (!m.fresh) { return E2EStatus::NoNewData; }
  // The CRC covers data ID, length, counter and payload,
  // so it shows almost every change to them.
  if ((m.length != c.length) || (m.counter > c.max_counter) ||
      (crc(c.data_id, m) != m.crc)) {
    return E2EStatus::Error;
  }
  if (!s.synced) {   // first valid message: nothing to compare with
    s.synced = true;
    s.last = m.counter;
    return E2EStatus::Initial;
  }
  // The last line handles the wrap, safely even for a 32-bit counter.
  const std::uint32_t delta = (m.counter >= s.last)
      ? (m.counter - s.last)
      : ((c.max_counter - s.last) + m.counter + 1U);
  if (delta == 0U) { return E2EStatus::Repeated; }
  s.last = m.counter;
  if (delta > c.max_delta) { return E2EStatus::WrongSequence; }
  return (delta == 1U) ? E2EStatus::Ok : E2EStatus::OkSomeLost;
}
```

## 16. Control loops, modes and data integrity

A coding rule can only do so much: in 23 of the 36 incidents we reviewed, the direct cause lay above the level of the code. This chapter covers that level: which inputs to believe, how a control loop runs and hands over, how the system reacts to a fault, and how its state survives a restart.

### Inputs and sensors

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| IN-01 | Must | Check every input in every cycle: finite, device status, range, rate of change and age. Derive the maximum age from the delay the loop can tolerate (CL-03). Treat a saturated reading as invalid and never integrate it. Give the control law a value with a validity flag and a timestamp, never the bare number. | ESA’s Schiaparelli lander integrated a saturated gyro reading and built up an attitude error of about 165°. The saturation flag was believed to last 15 ms, and the real duration was never recorded at acceptance. PX4 uses 40 ms as its default sensor timeout. | RT+ | [ESA: Schiaparelli inquiry](https://sci.esa.int/documents/33431/35950/1567260317467-ESA_ExoMars_2016_Schiaparelli_Anomaly_Inquiry.pdf); [PX4 DataValidator](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/src/modules/sensors/data_validator/DataValidator.hpp); [NPR 7150.2D §3.7.3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3) |
| IN-02 | Must | Flag a sensor whose raw value has not changed for a set number of samples, or reads all zeros or all ones. Exempt signals that may really stay constant, such as the speed of a parked vehicle. | A frozen sensor passes range and rate checks. PX4 flags 100 equal readings. A NASA voter failed a channel whose timestamp stood still for 20 frames, about 1 s. | RT+ | [PX4 DataValidator](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/src/modules/sensors/data_validator/DataValidator.hpp); [NASA TM-100007](https://ntrs.nasa.gov/api/citations/19870019975/downloads/19870019975.pdf) |
| IN-03 | Must | Hold the last good value only for a limited time. When the hold ends, run every check again on the new sample and limit the step. Test the trigger repeated at every spacing around the hold time. | On Qantas flight 72, an Airbus A330 held its angle-of-attack value for 1.2 s and then used the next sample without comparing or rate-limiting it. A second spike 1.2 s after the first pitched the aircraft down. | RT+ | [ATSB AO-2008-070 (mirror)](https://www.aussieairliners.org/a330/vh-qpa/QF72%20Incident%20Report%20A330%20VH-QPA%20ao2008070.pdf) |
| IN-04 | Must | Limit how long a filter or estimator may reject a sensor because it disagrees with the estimate. When the limit is reached, doubt the estimate: switch to another source or degrade. Reset the estimate to the measurement only if a second source or a physical check supports that measurement. | A wrong estimate rejects the good data that would correct it. ispace’s lunar lander shut out a healthy altimeter after a 3 km terrain step, took its altitude for zero at about 5 km, and ran out of fuel. PX4 resets its state estimate after prolonged rejection. | RT+ | [ispace: Mission 1 results](https://www.ispace-inc.com/2023/05/26/ispace-announces-results-of-the-hakuto-r-mission-1-lunar-landing/); [PX4 EKF guide](https://docs.px4.io/main/en/advanced_config/tuning_the_ecl_ekf.html) |
| IN-05 | Should | Require several bad samples in a row before a monitor trips, but stay within the time that MO-11 allows. Require more good ones before it trusts the source again. Treat a false trip as a hazard: set margins, retry and re-enable conditions, and test them with normal disturbances. | Ford’s brake booster could switch its motor off after a normal voltage dip, leaving the driver without power assist. A NASA voter took 20 bad frames to fail a channel and 40 good ones to re-admit it. | RT+ | [Ford recall 25V-488](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V488-4203.pdf); [NASA TM-100007](https://ntrs.nasa.gov/api/citations/19870019975/downloads/19870019975.pdf) |
| IN-06 | Must | Before a hazardous or irreversible action, check the derived state against physical limits and against evidence from a physically different source. Give no function hazardous authority from a single sensor, and limit the total effect of repeated commands. | Schiaparelli computed a negative altitude and released its parachute on it; nothing on board checked whether that was plausible. The 737 MAX directive describes repeated nose-down trim caused by one wrong angle-of-attack sensor. | RT+ | [ESA: Schiaparelli inquiry](https://sci.esa.int/documents/33431/35950/1567260317467-ESA_ExoMars_2016_Schiaparelli_Anomaly_Inquiry.pdf); [FAA AD 2020-24-02](https://www.govinfo.gov/content/pkg/FR-2020-11-20/html/2020-25844.htm) |
| IN-07 | Must | Never let a monitor or safety net depend on the sensor, data, thread or estimate that it checks. | The collision avoidance on NASA’s DART spacecraft used the same wrong navigation data as its guidance, and the collision happened. On the Cambrian rail line, one failed thread both withheld the speed limits and fed the display that staff used to check them. | RT+ | [NASA: DART mishap overview](https://www.nasa.gov/pdf/148072main_DART_mishap_overview.pdf); [RAIB report 17/2019](https://assets.publishing.service.gov.uk/media/5df8fa1be5274a08de86827d/R172019_191219_Cambrian_Coast_line.pdf) |
| IN-08 | If used | With redundant sensors, vote only on samples taken at the same time, and define what happens when two channels disagree. | Mid-value voting breaks down on samples with a time skew. With two channels you can see that they disagree, but not which one is wrong. Extends AU-21. | RT+ | [NASA TM-100007](https://ntrs.nasa.gov/api/citations/19870019975/downloads/19870019975.pdf); [NATO AOP-52 §D.1.25](https://www.cto.mil/wp-content/uploads/2025/08/AOP-52-EDB-V1E.pdf) |

### Control loops

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| CL-01 | Should | Order each cycle: sample, compute the output, write the actuator, update the controller state, then do everything else. | Work done after the write adds no delay between input and output. | RT+ | [IFAC control brief, pp. 50–51](https://www.kth.se/social/upload/4f311a97f2765461cf00000d/IFAC_control.pdf) |
| CL-02 | Should | Compute with the measured time between samples, limit it to a stated range, and recompute the coefficients that depend on it. Use a constant dt only where measured jitter stays below 5%, or 1% with a derivative term. | A nominal 10 ms loop that really ran at 2 to 18 ms performed badly with fixed coefficients. PX4 limits dt to 0.125–20 ms. The 5% and 1% limits are our reading of Wescott’s advice. | RT+ | [IFAC control brief, pp. 84–86](https://www.kth.se/social/upload/4f311a97f2765461cf00000d/IFAC_control.pdf); [PX4 rate control](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/src/modules/mc_rate_control/MulticopterRateControl.cpp); [Wescott: PID without a PhD](https://www.wescottdesign.com/articles/pid/pidWithoutAPhd.pdf) |
| CL-03 | Must | State the stability margin of each loop and show it. For linear loops, aim for 12 dB of gain margin and 45° of phase margin in the preliminary design, and keep at least 6 dB and 30° in the final one, with structural modes below −12 dB. A lower value needs a written reason. For other controllers, show stability by simulation over the whole parameter range. Write down the latency and the jitter each loop can tolerate, count at least one full cycle of delay in the analysis, and measure both on the target. | An average latency is not enough. One published 10 ms PID loop tolerates 7.8 ms of constant delay but at most 3.7 ms of jitter. The margins are the best practice of NASA’s guidance, navigation and control engineers for the two design reviews; NASA Goddard uses 6 dB and 30° as its guideline too. | RT+ | [Cervin et al.: The Jitter Margin](https://lup.lub.lu.se/search/files/6297295/8866295.pdf); [GSFC-STD-1000 rule 1.30](https://standards.nasa.gov/system/files/tmp/GSFC-STD-1000RevI_Approved_0.pdf); [NESC GN&C best practices](https://ntrs.nasa.gov/api/citations/20080008493/downloads/20080008493.pdf) |
| CL-04 | Must | Give every integrator anti-windup, driven by the command that really reached the actuator after all limits and overrides. Keep integrators in reset while the controller does not own the actuator, and load filter history from the first valid sample. | An integrator keeps growing while the output is saturated. In our test of the sample below, the loop settled 1.8 s after saturation ended; without anti-windup it had still not settled after 16 s. Filter history that starts at zero causes a spike in the first cycle. | RT+ | [IFAC control brief, pp. 47–51](https://www.kth.se/social/upload/4f311a97f2765461cf00000d/IFAC_control.pdf); [PX4 PID](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/src/lib/pid/PID.cpp); [ArduPilot AC\_PID](https://raw.githubusercontent.com/ArduPilot/ardupilot/master/libraries/AC_PID/AC_PID.cpp) |
| CL-05 | Must | Give every actuator one last output stage that checks for finite values, limits range and rate, and has a defined fallback value. Select there which single source commands it. Nothing may write to the actuator behind that stage. | It is the only place that sees what is really sent. PX4 replaces a non-finite output with the channel’s disarmed value. NASA warns that two control configurations in conflict can cause loss of control. AU-23 and AU-24 describe the same stage as a separate safety module. | RT+ | [PX4 mixer module](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/src/lib/mixer_module/mixer_module.cpp); [NESC GN&C best practices](https://ntrs.nasa.gov/api/citations/20080008493/downloads/20080008493.pdf); [Autoware command gate](https://autowarefoundation.github.io/autoware_universe/main/control/autoware_vehicle_cmd_gate/) |
| CL-06 | Must | Make every switch of mode, gain set, sensor or channel bumpless: start the new controller from the command now in force. State the largest allowed transient as a number and test every transition. | US airworthiness rules allow no more than a minor transient when an autopilot mode or sensor is switched, and no unacceptable thrust change when an engine control changes mode or channel. | RT+ | [14 CFR 25.1329](https://www.govinfo.gov/content/pkg/CFR-2023-title14-vol1/pdf/CFR-2023-title14-vol1-sec25-1329.pdf); [14 CFR 33.28](https://www.govinfo.gov/content/pkg/CFR-2023-title14-vol1/pdf/CFR-2023-title14-vol1-sec33-28.pdf) |
| CL-07 | Should | Take the derivative from the measurement, not from the error, and low-pass filter it. Build filters above second order from first- and second-order sections. | A step in the set-point then causes no derivative kick. High-order filters in direct form are very sensitive to rounded coefficients. | RT+ | [IFAC control brief, pp. 45, 66–68](https://www.kth.se/social/upload/4f311a97f2765461cf00000d/IFAC_control.pdf); [PX4 PID](https://raw.githubusercontent.com/PX4/PX4-Autopilot/main/src/lib/pid/PID.cpp) |
| CL-08 | Should | Run cooperating loops at integer rate ratios, and filter before every down-sampling step. | Other ratios give delays that drift over many cycles. After an overrun, skip the missed cycles instead of running them late (LP-03). | RT+ | [IFAC control brief, pp. 70, 78, 87–88](https://www.kth.se/social/upload/4f311a97f2765461cf00000d/IFAC_control.pdf) |

This PI step in C++17 follows CL-01, CL-02, CL-04 and CL-06. It compiles without warnings on GCC 15.2 and Clang 21.1. In 3,000,000 random steps, 681,443 of them with bad input, every output was finite, in range and rate-limited. In 3,000 hand-overs with different gains, errors and commands, it always started at the command in force. It has not been run on an embedded target, so measure its WCET on yours.

```cpp
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <type_traits>

// PI step with anti-windup and bumpless start. ref and meas have passed
// the checks of IN-01. In every cycle: sample, output(), write the
// actuator, then commit() what was really written.
struct PiConfig {             // check the table once, at load
  float kp, ki;               // output per unit of error; ki per second
  float kt;                   // anti-windup gain, 1/s: 0 < kt * dtMax <= 1
  float uMin, uMax, duMax;    // actuator range, largest change per second
  float dtMin, dtMax;         // accepted sample interval in seconds
};

struct PiOutput { float u; bool valid; };

class PiController {
 public:
  PiController(const PiConfig& c, float uNow) noexcept : c_{c} {
    reset(uNow, 0.0F, 0.0F);
  }

  // At start, at a mode change and after a long dropout:
  // begin from the command now in force.
  void reset(float uNow, float ref, float meas) noexcept {
    last_ = limit(uNow, last_);
    // Not clamped: the integrator may have to lie outside the range.
    const float i = last_ - c_.kp * (ref - meas);
    i_ = std::isfinite(i) ? i : last_;
    ready_ = false;
  }

  [[nodiscard]] PiOutput output(float ref, float meas, float dt) noexcept {
    e_ = ref - meas;
    v_ = c_.kp * e_ + i_;
    ready_ = std::isfinite(v_) && std::isfinite(dt) && dt > 0.0F;
    // Not valid: hold the last command. The caller limits how long (IN-03).
    if (!ready_) { return {last_, false}; }
    dt_ = std::clamp(dt, c_.dtMin, c_.dtMax);
    const float step = c_.duMax * dt_;
    const float lo = std::max(c_.uMin, last_ - step);
    const float hi = std::min(c_.uMax, last_ + step);
    return {std::clamp(v_, lo, hi), true};
  }

  // applied: what the last output stage really sent, after all limits and
  // overrides. Call it in every cycle, also when output() was not valid.
  void commit(float applied) noexcept {
    last_ = limit(applied, last_);   // the next step starts from here
    const bool update = ready_ && std::isfinite(applied);
    ready_ = false;
    if (!update) { return; }         // the integrator stays frozen
    const float i = i_ + dt_ * (c_.ki * e_ + c_.kt * (applied - v_));
    if (std::isfinite(i)) { i_ = i; }
  }

 private:
  // std::clamp lets NaN through, so replace it first.
  [[nodiscard]] float limit(float x, float fallback) const noexcept {
    return std::clamp(std::isfinite(x) ? x : fallback, c_.uMin, c_.uMax);
  }
  PiConfig c_;
  float i_{0.0F}, last_{0.0F}, e_{0.0F}, v_{0.0F}, dt_{0.0F};
  bool ready_{false};
};

// Age of a sample in ticks, correct across one wrap of the counter (TM-01).
// Copy the sample first, then read the clock. Just below zero means "just
// now", far below is a clock fault. GCC and Clang wrap the signed
// conversion; from C++20 on, the standard requires it.
template <class Tick>
[[nodiscard]] constexpr std::make_signed_t<Tick>
elapsed(Tick now, Tick stamp) noexcept {
  static_assert(std::is_unsigned_v<Tick>);
  const auto diff = static_cast<Tick>(now - stamp);
  return static_cast<std::make_signed_t<Tick>>(diff);
}

// In every cycle, with dt from the sample timestamps:
//   const PiOutput o = pi.output(ref, meas, dt);
//   pi.commit(writeActuator(o.u, o.valid));
// writeActuator is the last output stage (CL-05). It returns what it sent.
```

### Time

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| TM-01 | Must | Keep control time as integer ticks of one monotonic clock, 64-bit or with a proven wrap time, and convert only differences to floating point. Compute every age with one helper, such as elapsed() in the PI sample: copy the sample first, then read the clock, subtract as unsigned and read the result as signed. A few ticks below zero mean “just now”; more is a clock fault. 64-bit nanosecond counters may be compared directly. In test builds, start every counter shortly before it wraps. | A counter in the Boeing 787 generator control units overflows after 248 days of power, and all AC power can be lost. The Patriot system’s time conversion lost precision as uptime grew. Linux starts its tick counter five minutes before the wrap so that such bugs show early. | RT+ | [FAA AD 2018-20-15](https://www.govinfo.gov/content/pkg/FR-2018-10-16/html/2018-22152.htm); [GAO/IMTEC-92-26](https://www.gao.gov/assets/imtec-92-26.pdf); [Linux jiffies.h](https://android.googlesource.com/kernel/common/+/19bb609b45fb/include/linux/jiffies.h) |
| TM-02 | If used | Where time comes from PTP, gPTP or GNSS, publish the synchronisation status, limit how long you run without the master, and correct small offsets by rate, never by a step while control is active. Re-qualify the time base before you use it again. | A step in time looks like a huge dt or a stale sensor. By default, ptp4l steps the clock only at start. AUTOSAR reports a timeout and a time leap as separate flags. | RT+ | [ptp4l](https://linuxptp.nwtime.org/documentation/ptp4l/); [AUTOSAR StbM R24-11](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_SynchronizedTimeBaseManager.pdf) |
| TM-03 | Must | State the longest continuous power-on time the design allows. Before release, run 72 hours without a restart, or twice the longest power-on time if that is shorter, and plot timing, memory use, counters and clock drift. | Airbus A350 systems could lose communication after 149 hours of continuous power. NASA Goddard recommends a 72-hour run for its top mission classes; the shorter option is ours, for products that are switched off every day. No such run finds a 248-day fault, which is why TM-01 starts counters near the wrap. Fresh processes also flatter timing: standard hash containers keep their memory after mass erasure. | QA | [EASA AD 2017-0129](https://ad.easa.europa.eu/blob/EASA_AD_2017_0129.pdf/AD_2017-0129_1); [GSFC-STD-1000 rule 3.11](https://standards.nasa.gov/system/files/tmp/GSFC-STD-1000RevI_Approved_0.pdf); [Amini, CppCon 2022](https://www.youtube.com/watch?v=Ctfbs6UVJ9Y) |

### Modes, faults and restarts

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| MO-01 | Must | Define a boot, disarmed and failsafe value for every output, including the electrical level before the software runs. Enter a known safe state at start, restart and stop. | Until its driver starts, a pin has whatever level the board gives it. NASA requires a known safe state at first start and at every restart. | RT+ | [NPR 7150.2D §3.7.3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3); [PX4 actuator guide](https://docs.px4.io/main/en/config/actuators.html) |
| MO-02 | Must | Define modes in one transition table. Reject undefined transitions, detect interrupted ones, and report every mode change. Test every pair of state and event. | An undefined or half-finished transition leaves outputs and monitors in a combination that nobody analysed. AR-14 and AR-15 show ways to build the table. | RT+ | [NPR 7150.2D §3.7.3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3) |
| MO-03 | Must | Choose the fault reaction for each function and write it down: continue degraded, switch source, freeze, safe state or restart. A fault in a comfort function or a monitor must not switch off steering, braking, propulsion or guidance without a tested degraded mode. | In 13 of the 36 incidents, the shutdown, reset or monitor trip was itself the hazard. Ariane 501 was lost after both inertial units stopped on the same conversion error. In Honda’s recall, an error in the driver-attention function could switch power steering assist off. | RT+ | [Ariane 501 inquiry (mirror)](https://www.di.unito.it/~damiani/ariane5rep.html); [Honda recall 26V-721](https://static.nhtsa.gov/odi/rcl/2026/RCLRPT-26V721-7592.pdf) |
| MO-04 | Must | Record the cause of every reset and count resets in a row. After a set number, start a minimal mode that skips the failing step and loads no stored state it cannot verify. | The Spirit rover kept resetting because every start ran into the same file-system fault. A hardware command to start without the flash file system stopped the loop. | RT+ | [Reeves and Neilson: Spirit](https://www.cs.princeton.edu/courses/archive/spr08/cos333/mars.rover.pdf); [GSFC-STD-1000 rule 2.26](https://standards.nasa.gov/system/files/tmp/GSFC-STD-1000RevI_Approved_0.pdf) |
| MO-05 | Must | Keep safety state and confirmed faults in non-volatile memory, and check them again after every restart. Clear or re-qualify latched flags, filters and offsets at every change of mode or source. | An inertial unit in a Boeing 777 used data from sensors already known to have failed. Mars Polar Lander probably cut its engines about 40 m above the ground, because a false touchdown signal from leg deployment stayed latched. | RT+ | [FAA AD 2005-18-51](https://www.govinfo.gov/content/pkg/FR-2005-09-09/pdf/05-17762.pdf); [Mars Polar Lander report](https://ntrs.nasa.gov/api/citations/20000061966/downloads/20000061966.pdf) |
| MO-06 | Must | Define the behaviour for supply dips: no wrong output or message during the dip, automatic return to normal, and a stated recovery time. Test dips of different depth and length in every mode. | US engine-control rules require normal operation to resume when aircraft power returns. Ford’s brake-booster recall began with a normal voltage dip (IN-05). | RT+ | [14 CFR 33.28](https://www.govinfo.gov/content/pkg/CFR-2023-title14-vol1/pdf/CFR-2023-title14-vol1-sec33-28.pdf) |
| MO-07 | Should | Run built-in tests at power-up, including the monitors and backup channels, and continuously in operation. Block operator-started tests while the system is controlling. | A dead monitor or backup stays hidden until it is needed. | RT+ | [MIL-F-9490D §3.1.3.9 (inactive)](https://everyspec.com/MIL-SPECS/MIL-SPECS-MIL-F/download.php?spec=MIL-F-9490D.026060.pdf); [14 CFR 33.28](https://www.govinfo.gov/content/pkg/CFR-2023-title14-vol1/pdf/CFR-2023-title14-vol1-sec33-28.pdf) |
| MO-08 | If used | For an operator or remote command that can cause a hazard, require two independent actions, check its order and the current state, and use absolute commands (“open”) instead of toggles. | A lost or repeated toggle leaves the system in the opposite state. NASA requires two independent operator actions for overrides, and rejection of commands that arrive out of order. | RT+ | [NPR 7150.2D §3.7.3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3); [JPL design principles](https://d2pn8kiwq2w21t.cloudfront.net/documents/jplrules_DocID_43913_11_v3-pdf_External_Release_V4.docx) |
| MO-09 | If used | Treat a peer controller’s reset, silence, late start or incomplete message as a normal event with a defined reaction, and test each one. | In Jeep’s 2025 recall of 24,238 vehicles, incomplete communication after an over-the-air telematics update could reset the hybrid controller. | RT+ | [Jeep recall 25V-710](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V710-7238.pdf) |
| MO-10 | If used | Show that no single input, time value or software defect can stop all redundant channels at once. Set aside any input that has caused a fault, so the backup does not process it again. | The UK flight-plan system stopped on 28 August 2023 when the primary and its identical backup both failed on the same valid plan within 20 seconds. Ariane 501 and the 787 generator units show the same pattern. | RT+ | [NATS incident report (CAA)](https://caa.co.uk/publication/download/20648) |
| MO-11 | Must | For each safety goal, write down how long the product can live with the fault before it becomes dangerous (in cars, the fault tolerant time interval, FTTI). Detection, debouncing and reaction must fit inside that time. If the reaction is a reset, so must the restart up to the first valid output. Measure the time in the fault-injection tests (V-12). | The right reaction that comes too late prevents nothing. NASA requires safety-critical software to react to an off-nominal condition fast enough to prevent the hazardous event. | RT+ | [NPR 7150.2D §3.7.3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3); [TI: fault tolerant time interval](https://www.ti.com/document-viewer/lit/html/SFFS889/GUID-2348D7FE-1722-4D82-BC93-5A874E87F8BC) |

### Memory and stored data

| ID | Priority | Rule | Why | Tag | Sources |
| --- | --- | --- | --- | --- | --- |
| DI-01 | If used | Where the memory has error correction (ECC), enable it, scrub the memory, and count and report corrected errors. Confirm at every release that the protection is still active. | Scrubbing repairs single-bit errors before they pile up into uncorrectable ones. EASA’s 2025 emergency directive for the A320 family addressed a susceptibility that a software update had introduced; Airbus links it to solar radiation. | RT+ | [Linux: memory scrubbing](https://docs.kernel.org/edac/scrub.html); [EASA news on AD 2026-0134](https://www.easa.europa.eu/en/newsroom-and-events/news/easa-issues-ad-2026-0134-superseding-emergency-airworthiness-directive-2025-0268-e-airbus-320-family); [Airbus statement](https://www.airbus.com/en/newsroom/press-releases/2025-11-airbus-update-on-a320-family-precautionary-fleet-action) |
| DI-02 | Should | Check the CRC of code, constants and calibration tables at load. Repeat the check in the background only if the safety case needs it, with a fixed number of bytes per cycle. | A corrupted constant changes the control law without any other symptom. NASA’s cFS has a ready-made app for the background check. | RT+ | [cFS Checksum app](https://raw.githubusercontent.com/nasa/CS/main/docs/dox_src/cfs_cs.dox) |
| DI-03 | Should | Store the few variables whose corruption is dangerous, such as mode, armed state and limits, twice: the value and its complement, in separate memory areas. Compare them at every read. | ECC does not stop a stray write by software. NASA requires safety-critical software to detect inadvertent memory changes and recover to a safe state. | RT+ | [Koopman: data corruption](https://betterembsw.blogspot.com/2014/05/mitigating-data-corruption.html); [NPR 7150.2D §3.7.3](https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7150_002D_&page_name=Chapter3) |
| DI-04 | If used | Write non-volatile data to two slots in turn: the data first, then its CRC and sequence number. Load the newest valid slot, and fall back to safe defaults if both are bad. Skip unchanged writes, and calculate the memory’s life from the write rate. Never erase or write the flash bank that the control code runs from while it controls. | Power can fail during any write. At 100,000 write cycles, a cell lasts ten years only if it is written no more than once every 53 minutes. On an STM32G0, for example, a flash read during an erase or a write stalls the bus until it ends. Parts with two banks can read one while they write the other. | RT+ | [littlefs design](https://raw.githubusercontent.com/littlefs-project/littlefs/master/DESIGN.md); [Koopman: EEPROM wear](https://betterembsw.blogspot.com/2015/07/avoiding-eeprom-wearout.html); [ST RM0444](https://www.st.com/resource/en/reference_manual/rm0444-stm32g0x1-advanced-armbased-32bit-mcus-stmicroelectronics.pdf) |

## Appendix: sources and retired rule IDs

Every item on [Awesome Perf C++](https://fenbf.github.io/AwesomePerfCpp/) was attempted. About 100 were read in full or in part, about 20 only through abstracts or tables of contents, and 12 could not be reached. archive.org was blocked from the reading environment, which accounts for most of the 12. "Slides" means the conference slide deck was read, not the video.

### Talks

| Year | Talk | Read |
| --- | --- | --- |
| 2026 | Godbolt, Benchmarking: It's About Time (C++Now) | Slides |
| 2026 | Naraghi, chess move generation; Drakeford, reproducible numerics | Abstract |
| 2025 | Romeo, practical DOD; Hauser, CTRACK | Slides |
| 2025 | Morrison, binary serialization | Abstract (deck over 10 MB) |
| 2024 | Gross, ultrafast trading; Krzikalla, std::simd; Maniscalco, Work Contracts | Slides |
| 2023 | Bacherikov, mdspan; Shemesh, virtual functions (image-heavy); Roberge, DOD (first half) | Slides |
| 2022 | Slotin, binary search; Amini, allocators; Drakeford, SIMD types (partial) | Slides |
| 2021 | Pikus, branchless; Falcou/Yaroshevskiy, EVE; Wong/McKenney/Michael, Concurrency TS v2 (first half) | Slides |
| 2020 | Steagall, SIMD-thinking part 1; Bastien, JIT | Slides |
| 2020 | Steagall, part 2 | Not read |
| 2020 | Berger, Performance Matters | Coz and Stabilizer papers (deck over 10 MB) |
| 2019 | Kulukundis, Abseil hashtables; Godbolt, path tracing | Slides |
| 2019 | Al Bahra/Khuong, memory models | Abstract and blog summary |
| 2018 | Pikus, Design for Performance; Talbot, Moving Faster (C++Now deck) | Slides |
| 2018 | Skarupke, better than unordered\_map | Speaker's blog post (no slides exist) |
| 2017 | Pikus, C++ atomics | Slides |
| 2017 | Kulukundis, cache-friendly hash table | Abstract and SwissTable design doc |
| 2017 | Carruth, Going Nowhere Faster | Not reachable |
| 2016 | Alexandrescu, Fastware; Doumler, C++Now deck; Turner, Practical Performance Practices; McKenney; Dechev/Zhang (skimmed); Haines, compiler switches | Slides |
| 2016 | Stone, exceptions; Doumler, CppCon; Pretorius, hash tables | Abstract |
| 2016 | Carruth, hybrid data structures | Abstract and third-party notes |
| 2016 | Bentley, Colony | WG21 paper P0447 only |
| 2015 | Adelstein-Lelbach, benchmarking | Slides |
| 2015 | Carruth, Tuning C++; Carruth, Understanding Compiler Optimization | Abstract |
| 2015 | Alexandrescu, Writing Fast Code I/II | Not reachable (archive.org) |
| 2014 | Meyers, CPU caches; Alexandrescu, optimization tips; Carruth, efficiency with algorithms | Slides |
| 2014 | Acton, Data-Oriented Design | Abstract and Overload 167 analysis (deck over 10 MB) |
| 2013 | Parent, C++ Seasoning | Slides |
| 2013 | Alexandrescu, Writing Quick Code; Lavavej, rand() | Abstract |

### Articles, sites and books

| Group | Read in full or in part | Abstract, TOC or landing page only | Not reachable |
| --- | --- | --- | --- |
| Getting Started | Core Guidelines Per section; Kennelly, How to microbenchmark; Google Benchmark guide; Meyers handouts; Slotin ToC and branchless chapter | Carruth talk; perf-ninja README | — |
| Measurement and profiling | Kennelly; Strobelight; Bakhvalov memory profiling pt. 1; Filipek microbenchmark libraries; Filipek optimization start; Windows timing comparison; Core Guidelines; C++ Best Practices | ETW Central (index only) | Klingler, gprof/Valgrind/gperftools |
| CPU, caches, data layout | Black DOD; Pranckevičius (both posts); Wicht; Haertel; Giesen; Ostrovsky; Barczak; NERSC roofline; PAPI; Dawson subnormals | pb\_ds tests (overview); Intel optimization manual (landing page) | Realm binary search |
| Modern C++ and allocation | Filipek: hardening (paywalled numbers), mdspan, from\_chars, ranges, PMR; Alexandrescu three tips; Lemire paper (about 72%) | — | — |
| Concurrency and low latency | Bakhvalov thread scaling pt. 1; Rigtorp ring buffer; Rigtorp spinlock; Bisqwit OpenMP | — | — |
| Compilers and vectorization | Bogosavljević loop optimizations; Clang PGO; ThinLTO; LLVM auto-vectorization | — | — |
| GPU and heterogeneous | NVIDIA kernel fusion; CUDA Best Practices (about 84%); oneAPI guide (4 pages) | oneAPI full ToC | — |
| Sites and blogs | Posts from C++ Stories, Lemire, Random ASCII, ryg, Supercomputing Blog, Muła, Wescott | Agner Fog forum and resources pages | — |
| Books (free) | Fog, Optimizing software in C++ (most chapters); Bakhvalov, perf-book (core chapters); Slotin, Algorithms for Modern Hardware (about 35 pages); Wikibooks Optimizing C++ | — | — |
| Books (paid) | Guntheroth's bibliography | Gregg, Williams, Kukunas (tables of contents) | Guntheroth Optimized C++, Wescott, Preisz, Software Optimization Cookbook |
| Tools and libraries | 29 of 35 official pages or READMEs | Nonius, Nsight Systems, UltrafastSecp256k1 (partial) | AMD uProf, TAU, Oracle Developer Studio |

### Worth reading next (cited by the sources, not on the list)

- ISO/IEC TR 18015, Technical Report on C++ Performance: covers embedded systems and hardware access.
- Quiroz (1998), "Using C++ Efficiently in Embedded Applications", and Saks (2002) on run-time overhead and hardware registers. Both are cited in Guntheroth's bibliography.
- The licensed texts of MISRA C++:2023, ISO 26262 and DO-178C, which you need for any compliance claim.

### Sources beyond Awesome Perf C++ (chapters 12–14)

Found by web search in December 2026 and read directly unless marked otherwise.

| Area | Read in full | Partly read or secondary | Not reached |
| --- | --- | --- | --- |
| Linux RT setup | Kernel docs: NO\_HZ, sched-rt-group, PREEMPT\_RT differences, PM QoS; Ubuntu RT boot configs; clock\_nanosleep(2); cyclictest(8); ROS 2 real-time background | — | Linux Foundation realtime wiki (403); ROS 2 real-time demo and ROSCon cactus-rt slides (bot protection) |
| Real-time C++ talks and articles | Cook, CppCon 2017 slides (unofficial mirror); Gross, CppCon 2024 slides; Doumler, locks in real-time audio; Clang RTSan and function effect analysis docs; P1478R8; P2530R3 | Doumler CppCon 2021 (via Antonov's write-up); farbot README; Meeting C++ 2019 abstract | Bencina, Real-time audio programming 101; Boehm's seqlock paper; Doumler/Renn-Giles Real-time 101 slides |
| Flight frameworks and patterns | NASA F´ overview, framework, memory management, component selection, health checking, ActiveRateGroup SDD; QP active object and product pages; Boost.SML; ETL docs and error handler | F´ Health and WatchDog SDDs (snippets); NASA cFS (snippets) | Static scheduling lecture notes (403); Burns & Davis mixed-criticality review (abstract only) |
| Types and numerics | foonathan strong typedefs; Embedded Artistry type\_safe; mp-units affine space; CNL | — | mp-units getting-started page (404) |
| Coding standards | Power of 10; JPL C standard (unofficial mirror); AUTOSAR C++14 R17-03; C++ Core Guidelines; ESA BSSC(2000)1; F´ code style (mirror) | SEI CERT C++ (rule titles only); MISRA C++:2023 (vendor overviews and GitHub’s public rule list) | HIC++ v4 (registration required); AUTOSAR R19-03 (file too large); ECSS-E-ST-40 / Q-ST-80 |
| C++26 safety papers | P2795R5 (erroneous behaviour); P3471R4 (library hardening); P3878R1; P4186R0 (profiles toward C++29); Hagenberg trip report | Adoption status of P2795 and P3684 (snippets) | — |
| Verification and test | AbsInt aiT and Astrée pages; RapiTime; Rapita blog and "Seven roadblocks" paper; Renwick et al. CC'19; NI testing guide; Embitel fault injection; ARINC 653 overview | Liu & Layland and Locke on rate-monotonic scheduling (secondary sources) | Qt C++ MC/DC paper (binary PDF) |

Two gaps are still open: ABA handling had no concrete public source, and no source explained how MC/DC is reported per template instantiation. For the second, check the documentation of your coverage tool, for example RapiCover or VectorCAST.

### Repositories and documents behind chapter 15

Researched in December 2026.

| Area | Read | Partly read or secondary | Not reached |
| --- | --- | --- | --- |
| Flight software | PX4 docs (uORB, architecture, parameters, simulation, logging, unit and fuzz tests); ArduPilot dev docs (threading, style guide, autotest, example sketches) and AP\_Scheduler.cpp; cFE Application Developer's Guide §4–8; FPP User's Guide (large parts); F´ rate-group, health-checking and sequencing pages; Copilot and Ogma READMEs; Basilisk C++ messaging; Paparazzi modules wiki; NASA SWEHB SWE-061 and SWE-135; NASA Ingenuity Flight 6 blog | F´ Health, ActiveRateGroup and CmdSequencer SDDs (snippets); TASTE (landing page only) | Basilisk coding guidelines (404); cFS OSAL and coding standard; JSF/F-35 lessons |
| RTOS and middleware | Zephyr coding guidelines, memory domains, kernel objects, threads, safety overview; FreeRTOS Kernel Book ch. 13; RTEMS 6.2 rate-monotonic manager; seL4 MCS tutorial and FAQ; iceoryx CONTRIBUTING and chunk-header design; iceoryx2 README and book; realtime\_tools headers and guide; ros2\_control hardware guide; Orocos task context; cactus-rt; EVL thread API; LinuxCNC latency test; ELISA working groups | IgH EtherCAT API (first part only); FreeRTOS-MPU (commit mirror) | freertos.org MPU and static-allocation pages; ESA RTEMS qualification site (403); SOEM docs (login); eCAL and NuttX safety docs (not fetched) |
| Automotive | AUTOSAR R22-11 E2E Protocol, Execution Management and Platform Health Management; openpilot SAFETY.md; opendbc safety.h and lateral.h; panda; Apollo Cyber RT scheduler (Chinese); Eclipse S-CORE features; Autoware C++ guidelines; ros-safety software\_watchdogs; Menard et al. on Adaptive AUTOSAR determinism | Apex.Grace (vendor blog); vsomeip (README only) | Apollo English scheduler doc (404); Biondi & Di Natale RTAS 2018; Bosch LET papers |
| Multicore and timing | EASA AMC 20-193; MemGuard (RTAS 2013); kernel resctrl and MPAM docs; Kopetz & Bauer TTA preprint; Pazzaglia et al. DAC 2021 (LET); Dagstuhl 18092; Rapita AMC 20-193 page | arXiv 2305.02121 and 2101.02204 (abstracts) | FAA CAST-32A (403; EASA AMC 20-193 was read instead); Wilhelm et al. on predictability; Arm MPAM guide; TTEthernet / AS6802 |

One open point: the redundancy check in openpilot's safety code is marked as not yet enforced.

### Sources behind the priorities, the checklists and chapter 16

Read in December 2026. The third column names sources that were read only once, in part or as an abstract. Check them yourself before you rely on a detail.

| Area | Read | Read once, in part or as an abstract | Not reached |
| --- | --- | --- | --- |
| Incidents in space and aviation | Ariane 501 inquiry (mirror); Reeves on Mars Pathfinder (mirror); NASA reports on Mars Climate Orbiter, Mars Polar Lander and DART; Reeves and Neilson on Spirit; ESA on Schiaparelli; NASA’s safety panel on Starliner; ispace; FAA rules on the 787, 737 MAX, 777 and A320; EASA directives on the A320 and A350; Airbus on the A320; ATSB on Qantas flight 72 (mirror) | JAXA on Hitomi (Japanese); GAO on Patriot; two US Air Force reports on the F-35 (mirror); FAA directive on the 737NG | Accident reports on the 737 MAX |
| Incidents on road and rail, in air traffic control and IT | Recall reports to NHTSA by Honda, GM, Volvo, Jeep, Ford and VW; RAIB on the Cambrian Coast line; NATS on 2023 and 2026 (preliminary); CrowdStrike | Leveson and Turner on Therac-25; the Cruise and Waymo recalls; CAA final report on NATS 2023 | NASA’s appendix on Toyota’s software |
| Control loops, sensors, time and modes | IFAC control brief; Cervin et al. on the jitter margin; Wescott on PID; NASA GSFC-STD-1000; NESC best practices for guidance and control; 14 CFR 25.1329 and 33.28; NASA NPR 7150.2D; source code of PX4, ArduPilot and Autoware; linuxptp | NATO AOP-52; MIL-F-9490D | – |
| Coding standards and reviews | Power of 10; JPL C standard (mirror); JSF AV C++; MISRA Compliance:2020; MISRA’s page on TC1; GitHub’s list of MISRA C++:2023 rules; Boogerd and Moonen (2008, 2009); Facebook and Google on static analysis; Google, Microsoft and Cisco on code review | Umer on language models and MISRA C++ (abstract) | The licensed standard texts |
| Testing | Mutation testing at Google and on nuclear firmware; ArduPilot bug study; PX4 bench tests; opendbc’s planted violations; NASA software engineering handbook | Klooster et al. on fuzzing in CI (abstract) | – |
| Linux, compilers and tools | Kernel real-time and scheduler docs; LLVM 22 and 23 release notes; glibc manual; C++ paper P1478R8; OpenSSF hardening guide; Ferrocene’s known problems; GCC and Clang docs on coverage, sanitizers and AArch64 options; Mull, AFL++, libFuzzer, CodeQL and Cppcheck pages; hawkBit | aiT, RapiTime and Astrée (vendor pages only) | – |
| Interrupts, DMA and task timing on microcontrollers | Zephyr’s cache guide; TI on the fault tolerant time interval | Regehr’s chapter on interrupts; Regehr and Duongsaa on interrupt overload; Eyles on Apollo 11; ST AN4839 and RM0444; Buttazzo et al. and Feld et al. on engine tasks; AUTOSAR OS; FreeRTOS Kernel Book, chapter 4 | – |
| Security and regulation | SBOM guidance of July 2026; EASA concept paper on AI (draft issue 03) | UN R155 and R156; EU Cyber Resilience Act; RTCA security page | FAA and ISO websites |

### Retired rule IDs

These 53 rules repeated others and were merged into them. Their IDs will not be used again.

| Chapter | Retired rule → rule that covers it now |
| --- | --- |
| 2 | M-11 → TM-03 |
| 3 | D-13 → S-25 |
| 4 | C-09 → X-01; C-10 → C-03; C-14 → AU-16, AU-18 |
| 5 | T-11 → P-01 |
| 7 | N-04 → N-01 |
| 12 | OS-08 → M-07; API-02 → L-07; API-05 → C-03; API-07 → M-01; API-08 → T-04, L-04; X-02 → C-03; X-03 → C-04; X-06 → C-17; LP-04 → T-05; LP-06 → T-18 |
| 13 | AR-02 → LP-01; AR-03 → M-02; AR-05 → C-03; AR-12, AR-13 → AR-11; AR-17 → S-16; AR-18 → AU-12; AR-23 → N-16; AR-24 → M-02 |
| 14 | S-12 → AR-16; S-14 → L-01; S-17, S-18 → L-02; S-19 → L-06; S-21, S-22 → L-08; S-23 → N-07; S-30 → C-01; S-33 → C-18 |
| 15 | FS-05 → C-04; FS-07 → AR-01; FS-10 → AR-09; FS-12 → LP-05; FS-15 → S-34; FS-30 → V-13; RO-02, RO-03 → S-34; RO-10 → X-05; RO-11 → FS-06; RO-17 → C-04; RO-18 → LP-01; RO-26 → AR-09; RO-27 → V-04; RO-28 → RO-09; AU-05 → FS-08; AU-11 → FS-02 |
