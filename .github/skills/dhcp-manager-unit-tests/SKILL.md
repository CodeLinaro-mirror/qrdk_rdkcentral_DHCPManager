---
name: dhcp-manager-unit-tests
description: Add and extend gtest/gmock unit tests for rdkcentral/dhcp-manager with line and function coverage tracking, using a token-optimized, coverage-driven workflow. Use when asked to add UT support, write unit tests, raise coverage, or report token usage for that work in this repo.
---

# dhcp-manager unit tests (gtest/gmock) — token-optimized

Scope: this repo only (`rdkcentral/dhcp-manager`). Generalize for other repos later by swapping §3 (layout), §4 (module map) and the build flags.
Progress and token data live in [`docs/unit-testing/UNIT_TEST_EFFORT_REPORT.md`](../../../docs/unit-testing/UNIT_TEST_EFFORT_REPORT.md). Update it as you work, not at the end.
For a new repository, start from [`UNIT_TEST_EFFORT_REPORT_TEMPLATE.md`](../../../docs/unit-testing/UNIT_TEST_EFFORT_REPORT_TEMPLATE.md) and create a repository-specific report; do not copy this repo's `phases.json` because it contains local session-tracking state.
For a new repository skill, use [`UNIT_TEST_SKILL_TEMPLATE.md`](../../../docs/unit-testing/UNIT_TEST_SKILL_TEMPLATE.md) as the starting point, then replace its profile and validate all commands and coverage scope.

## 1. Token rules (apply every turn)

1. **Coverage drives reading.** Never read a whole source file. Get the uncovered line ranges from lcov (§6), then `view` only those ranges plus the function signature above them.
2. **Smallest runnable unit.** Build and run one test binary / one `--gtest_filter` at a time. Run the full suite only at phase gates.
3. **Trim tool output.** Pipe builds and tests through `grep -E "error|Error|FAILED|PASSED|undefined reference" | head -40`. Never paste full logs into the conversation.
4. **Batch by function family.** Write all tests for one source file (or one function family) in a single `create`/`edit`, compile once, fix all errors together.
5. **Table-driven first.** `source/TR-181/middle_layer_src/cosa_dhcpv4_dml.c` (~10.5k LOC) and `cosa_dhcpv6_dml.c` (~8.3k LOC) are mostly repetitive `GetParamXxxValue` / `SetParamXxxValue` / `Validate` / `Commit` / `Rollback` handlers. Cover them with `TEST_P` / data tables (`{paramName, input, expected}`), not one hand-written test each.
6. **Reuse, don't re-derive.** One shared fixture + mock set per test binary (§3). Copy mock wiring from the reference repos instead of reading their sources in full.
7. **Cheapest coverage first.** Order: pure helpers/parsers → file/sysevent/syscfg-driven logic → DML handlers (table-driven) → threads/IPC/controller state machines → `main`/SSP glue.
8. **Stop reading when blocked.** If an uncovered region needs more than ~2 failed attempts (untestable hardware path, `while(1)` loop, `exit()`), record it in the report's *Exclusions* table with a reason and move on.
9. **No speculative work.** No new tooling, refactors of production code, or docs beyond what a phase needs. Production-code seams (e.g. `#ifdef UNIT_TEST_DOCKER_SUPPORT` wrappers) only when a function cannot be reached otherwise; list each one in the report.
10. **Use subagents sparingly** (each repeats context cost): only for independent modules in parallel, with a prompt that names the file, the uncovered ranges, the fixture header and the exact build/run command.

## 2. Docker environment

- Compile, run tests, build shared mocks, execute regression builds and generate coverage **inside the supported Linux Docker environment** (CCSP/rbus/sysevent headers, `-lgcov`). The reference CI image is `ghcr.io/rdkcentral/docker-rdk-ci:latest` (used by `provisioning-and-management`); verify the target repo's documented image and invocation before adopting it.
- Phase 2 must establish a working local Docker daemon/context, verify it with `docker context show` and `docker info`, and record the image, invocation, bind mounts and dependency/output persistence in the report. Reuse an already working setup; do not assume a Docker CLI connection means the daemon is local or reachable.
- Keep the repository mounted in the container and make generated binaries, coverage files and required mock dependencies accessible across commands. Do not install host-specific dependencies as a substitute for running the target build and tests in Docker.
- Dependencies/mocks come from `https://github.com/rdkcentral/gmock-broadband` (`develop`, cloned as `RdkbGMock`) via `docker_scripts/run_dependency.sh`; headers land in `$HOME/usr/include/rdkb`, mock libs in `$HOME/usr/local/lib` (`libmock_*.la`). Mocks available: ccsp_common, platform_hal, socket, secure_wrapper, safec_lib, psm, file_io, syscfg, sysevent, utopia, telemetry, rbus, rdk_logger, msgpack, util, pthread, cJSON, … (list `source/` of that repo; do not read mock sources unless a signature is needed).
- Reference implementations (copy patterns, do not re-read broadly): `lan-manager-lite/source/test/{Makefile.am,run_ut.sh,gtest_main.cpp,lmlite_mock.{h,cpp}}` and `provisioning-and-management/source/test/`.

## 3. Layout and conventions

```
source/test/
  run_ut.sh                # clone RdkbGMock, autogen, configure --enable-unitTestDockerSupport, make, run *.bin, lcov
  Makefile.am              # SUBDIRS of per-module test dirs
  <Module>/Makefile.am     # one binary per module: <Module>_gtest.bin (compiles the module's .c files + tests, links libmock_*)
  <Module>/<module>_test.cpp, <module>_mock.{h,cpp}, gtest_main.cpp
```

- `configure.ac`: add `--enable-unitTestDockerSupport` (replace the commented-out `gtestapp` block) → `AM_CONDITIONAL([UNIT_TEST_DOCKER_SUPPORT])` and `AC_CONFIG_FILES` for the test Makefiles; `source/Makefile.am` adds `test` to `SUBDIRS` under that conditional (same pattern as `lan-manager-lite`).
- Test Makefiles compile with `-fprofile-arcs -ftest-coverage`, link `-lgtest -lgmock -lgcov -lpthread`, `--coverage`, and `-DUNIT_TEST_DOCKER_SUPPORT`.
- Fixture per binary: a `::testing::Test` subclass that `new`s the mocks into `g_xxxMock` globals in the constructor and deletes them in the destructor (see `lmlite_mock.cpp`). `extern "C"` for C headers. Mocks are strict-by-need: use `NiceMock` unless the call is part of the assertion.
- `gtest_main.cpp` writes a JSON report to `/tmp/Gtest_Report/<Module>_gtest_report.json` (CI uploads it).
- Test naming: `TEST_F(<Module>Fixture, <Function>_<Condition>_<Expected>)`. Each function gets at minimum: success path, each distinct error return, NULL/invalid arguments, and boundary values.
- Add `.github/workflows/L1-tests.yml` (copy from `provisioning-and-management`) once `run_ut.sh` passes locally.

## 4. Module map (source LOC, `.c` only) and suggested order

| # | Module path | LOC | Notes |
|---|---|---:|---|
| 1 | `source/DHCPServerUtils/utils` | 316 | small, start here to prove the toolchain |
| 2 | `source/IPv6rtmon` | 410 | netlink/route monitor |
| 3 | `source/DHCPMgrUtils` (+`CustomOptions`) | 4,348 | controller, lease handlers, recovery, map APIs |
| 4 | `source/DHCPMgrInterface` | 1,689 | ifl queue/thread |
| 5 | `source/DHCPClientUtils` (v4, v6, plugins) | 1,865 | udhcpc/dibbler glue |
| 6 | `source/DHCPMgrSsp` | 1,204 | SSP/bus glue; `dm_pack_datamodel.c` is **generated** (see `cov_docker_script/component_config.json` pre-build) — exclude from coverage |
| 7 | `source/TR-181/board_sbapi` | 11,701 | sbapi + webconfig |
| 8 | `source/TR-181/middle_layer_src` | 28,899 | DML/internal/rbus — table-driven (rule 5) |
| 9 | `source/DHCPServerUtils/DHCPv4Server`, `DHCPv6Server` | 8,201 | built only when `DHCP_SERVER_SUPPORT`; native CI builds it disabled — enable in the UT configure |

Total ≈ 58.6k LOC of `.c`. Adjust order if the first binary shows a cheaper path.

## 5. Requirement and test-framework reuse decision

This skill's workflow is reusable, but its source paths, module map, mocks, Docker image/invocation, build commands and exclusions are dhcp-manager-specific. For another repo, first replace those in §§2–4 and the report's coverage scope; do not copy this module map or assume the same CI image/dependencies.

Start by reading the referenced requirement/ticket and mapping every acceptance criterion to a phase and verifiable artifact in the report. If the full ticket is unavailable, state that explicitly and base implementation only on acceptance criteria supplied by the requester.

Before changing build files, verify whether the repo already has working gtest/gmock support:

1. Inspect its test target, configure/build integration, Docker invocation, CI command, mocks and coverage command.
2. Run the existing suite using its documented CI command and confirm a passing test result plus an lcov tracefile with the intended production files.
3. If test support is present and works, mark it **existing/reused**, skip redundant framework implementation in Phase 3, and do not duplicate setup. Still verify shared mocks, Docker build/run, regressions and coverage. If some pieces are missing, implement only those pieces. A test directory or Makefile alone is not proof that support is complete.
4. Save this first successful coverage tracefile as the immutable baseline before adding tests. Freeze the eligible source-file set and exclusions at the same time. Record baseline absolute line/function coverage and each eligible file's uncovered line/function counts; create the initial functional-behaviour gap list as uncovered functions/behaviours are identified.
5. Report both overall absolute coverage (context) and progress against only the baseline gaps. For lines, `remaining = baseline-uncovered - newly-covered`; `gap progress = (baseline-uncovered - remaining) / baseline-uncovered`. Apply the same calculation to initially uncovered functions and identified behaviour gaps. A zero baseline-gap denominator is N/A (already satisfied), not 0%. Keep source list, compiler flags, exclusions and baseline test suite constant for comparisons.
6. Set the 25/50/75/90/100% gates relative to baseline gaps, not to all source lines. At each gate, each applicable remaining-gap metric must reach that milestone; at 100%, remaining gaps must be zero or explicitly justified in *Exclusions*. Never count baseline-covered code again as work completed.

Gate metrics are progress against the **initially uncovered baseline** (see §5). Also retain absolute line/function coverage for context. For dhcp-manager, the eligible source set is `source/**/*.c` excluding `source/test/**`, generated files and `/usr/*`; confirm it against the baseline lcov trace. Record function coverage at every gate (`FNH/FNF`) and a functional matrix (`behaviours covered / baseline behaviour gaps`).

| Phase | Work | Exit gate |
|---|---|---|
| 0 | This skill + effort report + token script | Report exists, token table renders |
| 1 | Review requirement acceptance criteria; inspect repo test support, CI, Docker and coverage scope | Requirements mapped; decide which existing setup is verified and reusable |
| 2 | Set up/configure and validate local Docker environment | Supported Linux image runs with repo/dependencies mounted; invocation and environment recorded |
| 3 | Add/complete gtest/gmock integration and shared mocks as needed | Required generic mocks are available; skip redundant framework changes when existing support is verified |
| 4 | Compile test targets and shared mocks in Docker | Build succeeds and executable unit-test binaries are produced (AC1, AC3) |
| 5 | Run unit-test binaries in Docker | Tests execute and produce clear pass/fail results (AC2) |
| 6 | Run existing component and applicable platform regression builds in Docker | Builds pass; any pre-existing or environment failures are recorded (AC4) |
| 7 | Generate coverage report and freeze baseline in Docker | Supported coverage tools produce line/function report over the agreed scope; baseline gaps recorded (AC5) |
| 8 | Tests closing up to 25% of baseline gaps | Applicable line, function and behaviour gap progress ≥ 25% |
| 9 | Tests closing up to 50% of baseline gaps | Applicable gap progress ≥ 50% |
| 10 | Tests closing up to 75% of baseline gaps | Applicable gap progress ≥ 75% |
| 11 | Tests closing up to 90% of baseline gaps | Applicable gap progress ≥ 90% |
| 12 | Tests closing up to 100% of baseline gaps (or max possible) | No remaining gaps, or every remaining gap documented in *Exclusions* with a reason |

**Functional coverage** = (a) function coverage from lcov and (b) for each public function, the behaviour classes exercised (success / each error return / NULL args / boundary). Track (b) in the report's module table as `behaviours covered / identified` — identify behaviours from the function's early returns and error branches while writing tests, not in a separate reading pass.

## 6. Coverage-driven loop (per module)

```bash
# inside the CI container, from repo root
./source/test/run_ut.sh                              # first time: full pipeline
make -C source/test/<Module> && ./source/test/<Module>/<Module>_gtest.bin --gtest_filter='<Fixture>.<Func>*'
lcov --directory source/test/<Module> --capture --output-file cov.info -q
lcov --remove cov.info '*/source/test/*' '/usr/*' "$HOME/usr/*" -o cov.info -q
lcov --list cov.info | tail -n +1                    # per-file line % and function %
# uncovered lines for ONE file, compact:
lcov --extract cov.info '*/<file>.c' -o - -q | awk -F'[:,]' '/^DA:/ && $3==0 {print $2}' | paste -sd' ' | fold -w 160
```

1. Pick the lowest-coverage file in the current module. 2. Dump its uncovered line numbers (above). 3. `view` only those ranges. 4. Write tests for that file in one batch. 5. Build, run filtered, fix. 6. Re-run lcov for that file only. 7. Update the report row. Repeat.

## 7. Phase bookkeeping (token measurement)

Token and AI-credit usage is read from the Copilot session log (`~/.copilot/session-state/<session-id>/events.jsonl`, `session.usage_record` events) by `scripts/token_usage.py`, bucketed by phase and work-step timestamps in `docs/unit-testing/phases.json`. The event records identify the model and whether a call was user- or agent-initiated. Unless a named subagent was actually invoked, report the executor as the **Copilot SDK main conversation agent**; do not infer a named agent identity from the model name.

```bash
S=.github/skills/dhcp-manager-unit-tests/scripts/token_usage.py; P=docs/unit-testing/phases.json
python3 $S --state $P add-session ~/.copilot/session-state/<id>/events.jsonl   # once per session (re-run after /resume into a new session)
python3 $S --state $P mark "<phase name>"                                      # at phase start; closes the prior phase
python3 $S --state $P close-phase                                              # at final phase completion (optional --at UTC timestamp)
python3 $S --state $P add-step "<work step>" --start "<UTC timestamp>"         # at each meaningful step; next step closes this interval
python3 $S --state $P report --md docs/unit-testing/UNIT_TEST_EFFORT_REPORT.md # refresh the table
```

Run `report` at each phase transition and at the end of each working session. Phase duration is **elapsed wall-clock time** from phase start to the next phase start or explicit close; it includes pauses and is not model-compute time. An open phase is shown with elapsed time as of report generation. Step intervals are UTC, inclusive at start and exclusive at end; starting a new step automatically closes the previous open interval. Usage from a turn that is still running lands in the next refresh. The report includes model, executor, request origin, duration and token/AIU totals by phase, plus model and token/AIU totals by work step. If a session log does not expose a named agent or per-step attribution, say so rather than estimating it.

## 8. Definition of done for each phase

- Gate in §5 met with `run_ut.sh` green (no failing/skipped-without-reason tests).
- Compile and execution evidence comes from the supported Docker environment; required shared mocks build and existing component/platform regressions are checked.
- Coverage artifact is generated using repo-supported tools and records absolute plus remaining-baseline line/function/behaviour gaps.
- Report updated: acceptance-criteria mapping, Docker invocation/image, test/build results, step log, coverage table, exclusions, production-code seams, elapsed wall time and token/credit table.
- Changes left uncommitted for user review unless the user asks to commit.
- **Lessons that would save tokens next time are appended to §1 of this file** — that is the artifact to distribute to other repos.
