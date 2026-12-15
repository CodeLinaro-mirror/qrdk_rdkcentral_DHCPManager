---
name: [repository]-unit-tests
description: [One-sentence description of when this repository's unit-test workflow skill should be used.]
---

# [Repository] unit-test workflow

This skill is configured for `[owner/repo]`. It describes how to assess,
implement, run and improve unit tests in that repository. Do not assume its
commands, mocks, Docker image or source scope apply to another repository.

The matching reusable progress-report starter is
[`UNIT_TEST_EFFORT_REPORT_TEMPLATE.md`](./UNIT_TEST_EFFORT_REPORT_TEMPLATE.md).
Copy it to the repository's report path and customize it before work begins.
Keep per-session token state local; do not copy another user's `phases.json`.

## 1. Repository profile

Fill this section from the target repository before using the workflow:

- Repository and branch: `[owner/repo, branch]`
- Requirement/ticket and acceptance criteria: `[key/link and criteria]`
- Languages/build system: `[languages, compiler, build commands]`
- Test framework/version: `[existing or required framework]`
- Unit-test entry point: `[test command/target]`
- Local Docker image and invocation: `[supported image, run command, volumes]`
- Shared mocks: `[existing shared mock library, build/link instructions]`
- Eligible production source paths: `[globs/directories]`
- Coverage tools/report paths: `[gcov/lcov/etc. and artifact locations]`
- Exclusions: `[tests, generated code, dependencies, unsupported targets]`
- CI and regression commands: `[component/platform build workflows]`
- Report and token-tracker paths: `[repo-local paths]`

Replace every placeholder and remove any irrelevant rows before adopting this
skill. Verify build and test commands rather than inferring them from filenames.

## 2. Token-efficient working rules

1. Use the existing build, test, mock and coverage tools; avoid adding tooling
   unless required.
2. Read uncovered lines/functions from the coverage report first. Inspect only
   the relevant source ranges and nearby signatures.
3. Build and run the smallest relevant test target/filter; run the full suite
   at acceptance gates.
4. Batch tests by source file or function family, compile once per batch, and
   keep command output concise.
5. Prefer existing shared mocks and fixtures. Add a mock to the shared library
   only when appropriate for reuse; record its build and link validation.
6. Exercise success, distinct error paths, invalid/null inputs, boundaries and
   requirement-specific behavior where applicable.
7. Record uncovered/unreachable behavior with a reason; do not hide gaps with
   exclusions that are not justified.
8. Track phase boundaries before work starts, then update the report as phases
   finish. Do not infer agent identity from a model name.

## 3. Assess existing framework and capture baseline

1. Read the requirement and map every acceptance criterion to a phase and
   verifiable artifact in the report. If the full ticket is unavailable, state
   that and use only criteria supplied by the requester.
2. Inspect test targets, configure/build integration, CI, Docker, mock
   libraries and coverage reporting.
3. Verify existing support by running it in the supported Docker environment.
   A test directory or Makefile alone is not proof that the workflow works.
4. If framework support works, mark it **existing/reused** and skip redundant
   setup. Still validate Docker, shared mocks, compile/run, regression builds
   and coverage. If partially present, implement only missing pieces.
5. Before adding coverage tests, preserve an immutable coverage baseline and
   freeze eligible files, compiler flags, test suite and exclusions.

For each metric, retain absolute coverage for context and calculate progress
only against gaps uncovered in the baseline:

`gap progress = (baseline gaps - current remaining gaps) / baseline gaps`

Track lines, functions and the functional-behavior matrix independently. Use
N/A when a baseline metric has no gaps; do not count baseline-covered code as
new progress. Keep the comparison scope constant.

## 4. Docker and acceptance workflow

Run all required compilation, shared-mock builds, tests, regression builds and
coverage commands inside the supported local Docker environment unless the
requirement explicitly specifies otherwise. Record the image, invocation,
mounts, dependency persistence and result in the report. Verify the Docker
daemon/context, not only the Docker CLI.

| Phase | Work | Evidence / exit gate |
|---|---|---|
| 0 | Initialize requirement, skill/report and tracking | Scope, acceptance criteria and tracking files established |
| 1 | Assess repository and existing test support | Reuse/implementation decision and baseline plan documented |
| 2 | Configure/verify Docker | Supported image runs with sources and dependencies available |
| 3 | Integrate test framework and shared mocks as needed | Required framework/mocks available; reused setup recorded |
| 4 | Compile test targets and mocks | Successful compile and executable binaries |
| 5 | Run unit tests | Clear pass/fail results and test output |
| 6 | Run component and applicable platform regression builds | Passing results or explicit failure triage |
| 7 | Generate coverage and capture baseline | Supported line/function reports and baseline gaps recorded |
| 8 | Close 25% of baseline gaps | Applicable line/function/behavior gap progress ≥ 25% |
| 9 | Close 50% of baseline gaps | Applicable gap progress ≥ 50% |
| 10 | Close 75% of baseline gaps | Applicable gap progress ≥ 75% |
| 11 | Close 90% of baseline gaps | Applicable gap progress ≥ 90% |
| 12 | Close 100% / maximum possible baseline gaps | No gaps remain, or all remaining gaps have documented reasons |

Map the target requirement's actual acceptance criteria to these phases. Add,
remove or combine phases only when the repository or requirement justifies it.

## 5. Coverage-driven iteration

1. Select the lowest-coverage eligible module/file.
2. Identify uncovered line/function ranges from the saved coverage report.
3. Inspect only those source ranges.
4. Add focused tests and shared mocks as appropriate.
5. Compile and run the smallest relevant test target in Docker.
6. Regenerate coverage using the repository's supported tools.
7. Update baseline-gap progress, absolute coverage, behavior matrix and
   exclusions; repeat until the next milestone.

Keep the baseline trace, current trace and generated report in the
repository-approved artifact location. Filter test, generated and external
code consistently at baseline and at every later measurement.

## 6. Token and elapsed-time tracking

Use the repository's tracker if available. Configure its report path and local
state path in the repository profile. Add the current Copilot session event log
locally; never commit machine-local session paths or raw session logs.

Mark each phase at its start and close it when the next phase starts or the
phase completes. Report model, request origin, token counts, AI credits and
elapsed wall-clock duration. Wall time includes pauses and is not active
model-compute time. Refresh the report at phase transitions and work-session
end. If usage records do not expose a named agent or exact attribution, state
the limitation instead of estimating it.

## 7. Definition of done

- Each required acceptance criterion has recorded evidence.
- Required shared mocks build and are reused or added in the correct library.
- Unit-test binaries compile and pass in the supported Docker environment.
- Component and applicable platform regression builds are validated.
- Coverage reports show absolute line/function coverage and progress against
  the initial uncovered baseline; functional behavior gaps are tracked.
- Every remaining gap at the final milestone is documented with a reason.
- Report includes phase status/time, token/credit usage, commands, results,
  exclusions and lessons learned.
- Changes remain local and uncommitted unless publication is explicitly
  requested.
