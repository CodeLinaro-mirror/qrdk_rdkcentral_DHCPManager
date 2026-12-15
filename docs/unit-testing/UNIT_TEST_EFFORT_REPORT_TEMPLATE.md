# [Repository] Unit Test Effort Report

Reusable starter for a repository-specific unit-test effort. Copy this file to
`UNIT_TEST_EFFORT_REPORT.md`, replace all `[placeholders]`, and tailor the
source scope, Docker setup, build/test commands, mocks, coverage filters,
acceptance criteria, exclusions, and phase statuses to that repository.

## 1. Objective and scope

- Repository: `[owner/repo]`
- Requirement/ticket: `[ticket key and link, or requester-provided requirements]`
- Languages/build system: `[languages and build system]`
- Supported local Docker image/invocation: `[image and command]`
- Eligible production source scope: `[source paths/globs]`
- Exclusions: `[tests, generated code, dependencies, platform-specific files]`
- Coverage tools: `[lcov/gcov or repo-supported tools]`
- Unit-test framework: `[gtest/gmock version or existing framework]`

Record whether the requirement's full ticket was available. If unavailable,
identify the supplied acceptance criteria used as the source of truth.

## 2. Phase plan and status

Mark each phase when it starts and ends so the token tracker records elapsed
wall time and model usage per phase. Skip redundant setup work only after
verifying that the existing path works.

| Phase | Scope | Exit criteria | Status | Elapsed time |
|---|---|---|---|---|
| 0 | Skill/report/tracking setup | Scope, report and tracking are established | `[status]` | `[from tracker]` |
| 1 | Requirement and repository assessment; inspect existing test support | Acceptance criteria mapped; reuse vs. implementation decision recorded | `[status]` | `[from tracker]` |
| 2 | Set up/configure and validate local Docker environment | Supported image runs with repository/dependencies available; invocation recorded | `[status]` | `[from tracker]` |
| 3 | Add/complete test framework integration and shared mocks as needed | Required mocks are available; existing setup reused where verified | `[status]` | `[from tracker]` |
| 4 | Compile test targets and mocks inside Docker | Build succeeds and executable test binaries are generated | `[status]` | `[from tracker]` |
| 5 | Run unit-test binaries inside Docker | Clear pass/fail results are captured | `[status]` | `[from tracker]` |
| 6 | Run existing component and applicable platform regression builds | Builds pass or failures are triaged and recorded | `[status]` | `[from tracker]` |
| 7 | Generate coverage report and capture baseline inside Docker | Coverage artifacts and baseline gaps are recorded for the agreed source scope | `[status]` | `[from tracker]` |
| 8 | Close up to 25% of baseline gaps | Applicable baseline-gap progress reaches 25% | `[status]` | `[from tracker]` |
| 9 | Close up to 50% of baseline gaps | Applicable baseline-gap progress reaches 50% | `[status]` | `[from tracker]` |
| 10 | Close up to 75% of baseline gaps | Applicable baseline-gap progress reaches 75% | `[status]` | `[from tracker]` |
| 11 | Close up to 90% of baseline gaps | Applicable baseline-gap progress reaches 90% | `[status]` | `[from tracker]` |
| 12 | Close up to 100% / maximum possible baseline gaps | No gaps remain, or every remaining gap is justified | `[status]` | `[from tracker]` |

### Acceptance-criteria traceability

| Criterion | Phase(s) | Evidence |
|---|---|---|
| Tests and required mocks compile in the supported Docker environment; binaries are generated | 2–4 | `[build command, result, binary paths]` |
| Test binaries execute with clear pass/fail results | 5 | `[test command and summarized results]` |
| Shared generic mocks are added/reused and build successfully | 3–4 | `[mock source/library and build result]` |
| Existing component and applicable platform builds remain unaffected | 6 | `[build commands and results]` |
| Coverage reports are generated with supported tools | 7–12 | `[coverage command/artifacts and measured coverage]` |
| `[Additional requirement-specific criterion]` | `[phase]` | `[evidence]` |

## 3. Token, credit and time accounting

Usage source: Copilot `session.usage_record` events. Add only the current
session's event-log path to the local `phases.json`; do not commit machine-local
session paths. Refresh generated tables with the repository's token tracker.

- Input tokens include fresh and cached tokens; total tokens = input + output.
- AI credits use the recorded AIU value. Preserve the usage unit and source.
- Elapsed phase time is wall-clock time between phase markers and includes
  pauses; it is not active model-compute time.
- Model and request-origin details come from usage events. Do not invent a
  named agent if the logs do not provide one.

<!-- TOKEN_TABLE_START -->
<!-- TOKEN_TABLE_END -->

## 4. Baseline and remaining coverage

Baseline trace: `[path/artifact]`  
Baseline captured before adding coverage tests: `[date/time or not yet captured]`  
Frozen eligible source manifest and exclusions: `[path or description]`

For each metric, report absolute coverage for context and progress only against
gaps uncovered in the baseline:

`gap progress = (baseline gaps - current remaining gaps) / baseline gaps`

Use N/A if the baseline has no gaps for a metric. Keep source files, compiler
flags, exclusions, and baseline test suite constant between measurements.

| Module/file group | Eligible LOC | Baseline line/function % | Baseline uncovered lines/functions | Current remaining lines/functions | Baseline-gap progress line/function | Behaviour gaps closed / baseline gaps |
|---|---:|---|---|---|---|---|
| `[module]` | `[count]` | `[line/function %]` | `[line/function counts]` | `[line/function counts]` | `[line/function %]` | `[covered / initial gaps]` |
| **Total** | `[count]` | `[line/function %]` | `[line/function counts]` | `[line/function counts]` | `[line/function %]` | `[covered / initial gaps]` |

Functional behaviour gaps: `[success paths, distinct errors, NULL/invalid arguments, boundaries, and requirement-specific cases identified at baseline]`.

## 5. Build, test and coverage evidence

| Check | Docker image/environment | Command | Result | Artifact/log |
|---|---|---|---|---|
| Shared mock build | `[image]` | `[command]` | `[pass/fail/not run]` | `[path]` |
| Unit-test compile | `[image]` | `[command]` | `[pass/fail/not run]` | `[binary/log]` |
| Unit-test run | `[image]` | `[command]` | `[pass/fail/not run]` | `[test report]` |
| Component regression build | `[image]` | `[command]` | `[pass/fail/not run]` | `[log]` |
| Platform regression build(s) | `[platform/image]` | `[command]` | `[pass/fail/not run]` | `[log]` |
| Coverage generation | `[image]` | `[command]` | `[pass/fail/not run]` | `[lcov/HTML report]` |

## 6. Exclusions and testability seams

| Source lines/functions or seam | Reason / change | Follow-up |
|---|---|---|
| `[file:lines or seam]` | `[reason]` | `[none or action]` |

## 7. Step log

| # | Date | Phase | Step | Result |
|---|---|---|---|---|
| 1 | `[date]` | `[phase]` | `[step]` | `[result]` |

## 8. Risks and lessons

- Risks/blockers: `[environment, build, dependency or coverage limitations]`
- Lessons to feed back into the skill: `[token-saving, testing or portability improvements]`
