# Changelog

All notable changes to this repository are listed here. The version of this repository is the version of the set of shared tools it holds.

## [Unreleased]

- **A check that did not run is not a pass:** `tools/build_test.py` fails when it finds no Python file, and ends with 75 (not done) when the tests could not run or a build is locked; folders above the repository no longer hide its files.
- **The host tests in WSL receive the variables that govern them** (`ALLOW_LOCAL_BUILD`, `URTC_SANITIZE`, `URTC_HOST_RUNNER`, `HOST_CC`).
- `run.bat` and `build-test.bat` keep the result; `bump_version.py` also moves the manifest; building never raises the version, and the documents say so.
- A header is taken as generated only when a comment says so; the workflow control also reads the actions of a repository and reports a write permission given to a whole workflow; the `coverage` of the CI is pinned.
- The copies of other repositories are behind until they take the set again.
- **The local check of a web app matches the CI:** `tools/build_test.py` runs `test:coverage` when the repository has it, says that the browser tests were not run, and `--e2e` runs them (off by default).
- `tools/build_test.json` runs the tests of this repository, so its own `test.sh` no longer only compiles; the `.bat` scripts are run for real by the tests on Windows.
- The set takes the git time limit of the translation check and the better reading of CI workflows of the manifest facts, which two repositories carried ahead of it; the documents no longer say the comparison runs every night.

### Fixed

- **`bump_version.py` no longer eats the blank line behind the version:** the pattern of the version line ended in `\s*$`, which also matched the line break and the blank lines that follow, so a bump rewrote `version = "0.0.9"` followed by an empty line (or the end of the file) without the line break and the blank lines; the line must now end after spaces or tabs only. `tests/test_bump_version_layout.py` covers the blank line, the final newline, several blank lines and the mirrored package version.

### Changed

- **The version odometer and the shared boundary checks are tested at their exact limits:** `tests/test_version_bump.py` covers every carry of the odometer of `bump_version.py` and of `bump_manifest_version.py` (three and four components, the step to four parts, the ceiling of each digit), the translation of a version into each native file, the reading and writing of a version, the changelog entry, the mirrored package versions, the lock files and the end-to-end bump and sync; `tests/test_vendored_policy_edges.py` covers the time limits read from the environment (zero, negative, `nan`, `inf`, text), the public/private boundary read without Git (binary files, skipped folders, a file without a final newline), the build and activate script checks, the parity of the translations and the file tree of a README; the suite has 338 tests and the READMEs say so.
- **The three failure branches of the fleet demonstration are tested:** `tests/test_fleet_simulation.py` now covers a family that is not clean at the start, a new version of the set that leaves no repository behind, and a family that does not heal; the suite has 191 tests and the READMEs say so.
- **The test launchers carry the licence line:** `files/test.sh` and `files/test.bat` (and the copies in this repository) start with the author line followed by `GPL-3.0-or-later - see LICENSE`, the same header as in the other family; the lock and the registry hold the new hashes.

## [0.1.2] - Author headers, a check against paths into user folders and current copies of the table of versions

### Changed

- The README now starts with the name and e-mail of the author.

- **The copies of the table of versions are current:** taken again from the shared code after the latest releases.

- **The copies of the table of versions are current:** taken again from the shared code after the latest releases.

- **Every source file names its author and contact address:** the header of the source files, scripts and workflows carries `Copyright (C) 2026 JuanenRac (Electro Hobby 3D)` with the address (only that line changes; code of other makers, generated files and the copies of the shared code are left as they are), and `tools/ci_validate.py` runs the new `tools/_file_headers.py`, which fails when a file lacks it (`--fix` writes it). Tests in `tests/test_file_headers.py`.

- **A versioned file can no longer name the home folder of a person:** `tools/ci_validate.py` runs the new `tools/_profile_paths.py` (the same check as URTC, URTC-COMMON and the other repositories of the family), which fails when a versioned text file holds a path such as `C:/Users/<name>/...` (with backslashes, or seen from WSL); placeholders such as `x` or `<workspace-root>` are fine. Tests in `tests/test_profile_paths.py`. The check is also one of the shared files: `files/tools/_profile_paths.py` is in the set and in the lock of this repository and in the tooling registry, so a repository can take it with the next version of the set.

## [0.1.1] - No scheduled triggers and a neutral profile name in the tests

- **The set no longer carries the dashboard notice workflow:** the canonical copy `files/.github/workflows/dashboard-dispatch.yml`, its line in the registry and in the lock, the lists of the tests and the documents, the pictures and the eight README files are brought to the 16 files that remain, so the check of the set passes again now that this repository does not carry the notice.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

- **The tests use a neutral profile name:** the fixtures that need a Windows profile path use `x`, not the name of a real account.

## [0.1.0] - Coverage floor of the set tools and a check that fails without the expected lock

- **The coverage floor is raised from 85 to 98 percent (measured 99.4):** the command lines of the set tools are tested where they must say no (a copy that differs, a wrong usage, a set that does not match itself, a fault that the report does not name), the comparison of the carriers of the URTC family with what the set renders, and the entry point that runs when each tool is started as a script.

- **A repository expected to carry the lock and without it fails the check:** until now it was only counted. `tooling_registry.py check` and the fleet simulation fail by default; `--allow-missing-lock` only counts it, for a repository that is being added.

## [0.0.9] - Union coverage of the C host suites, optional strict evidence check, one Unreleased heading and zizmor analysis

- **The documents say who carries the lock:** every repository of the family carries `tools/devtools.lock.json`; the status table, the manifest notes and the lock format no longer say that none had moved to it.

- **`status_lights.py` and `sync_manifests.py` are the same text as in the other families:** they carry the opt-in strict check of the evidence (`--strict-evidence`, off by default); the ceiling of the Security, Updates and Writing rows applies in A.R.M.O.R. repositories only, so nothing changes for URTC. 164 tests.

- **The coverage of the C host suites is the union of the lines the suites run:** `tools/run_host_tests.py` kept, for each source, the best figure of any one suite, so the lines that only another suite runs were not counted. It now reads the lines of every suite (`gcov -t`) and counts a line as run when any suite ran it, and as runnable when any suite compiled it.

- **The change log has one "Unreleased" heading:** a second, empty one was left between two releases; a test now allows only the first.

- **The README files and the file tree state the real number of shared files:** they said 18 and the set has 17; a test now compares them.

- **The workflows of this repository are analysed with zizmor:** `.github/workflows/zizmor.yml` calls the shared reusable workflow, pinned by its full commit SHA, on every change to a workflow and on main; only findings of high severity fail the job.

## [0.0.8] - The dashboard notice names the reason for its workflow_run trigger

- **The dashboard notice carries the reason for its trigger:** `files/.github/workflows/dashboard-dispatch.yml` marks the `workflow_run` trigger with the comment that tells the workflow analyser it is a same-repository CI run on main that checks out and runs no code from it, so the copies the repositories already carry are the canonical file again.

- **The README lists the new options of the tooling check:** the commands block shows `tooling_registry.py check --no-allow-missing-lock` and `devtools_set.py verify --repo PATH`. The README and its seven translations are updated.

- **A copy is compared with the canonical file, not only with its own lock, and a missing lock is counted:** `tools/devtools_set.py verify --repo PATH` compares the copies of a repository with `files/`, so an edit whose lock was recalculated is found; `tools/tooling_registry.json` lists `expected_repositories` (the repositories that must carry the lock) and `tooling_registry.py check` counts those without one, as a note by default (`--allow-missing-lock`, kept during one version) and as a failure with `--no-allow-missing-lock`. The virtual fleet gained the fault of an edit with a recalculated lock and the count of missing locks.
- **The simulation of the family can print its result as data:** `tools/fleet_simulation.py --json` prints the version of the set, the problems of the lock and of the workflows of each repository and the faults it injected, each with an identifier and whether the report named it; the verdict line goes to the error stream so the output stays valid JSON.

## [0.0.7] - The shared set carries the document policy check with its time limits

- **The shared set carries the document policy check with its time limits:** `files/tools/_doc_policy.py` is the canonical copy in which every git search and child process has a time limit (set by environment variables, with defaults), so a stuck step ends with a message instead of holding a runner; a search that runs out of time is read as one that could not check. The copy this repository carries, the lock, the registry and the template of the documentation repository hold the new copy.

- **The security check of the workflows has fewer gaps:** it also reads `*.yaml` files, finds `pull_request_target` as a list item, in an inline list or on the `on:` line, asks for an image digest on `docker://` actions and names `permissions: write-all`; a comment or a condition that only mentions the event is not a finding. Tests cover each form.
- **A virtual family of repositories takes the set, is broken and heals, with no real repository:** `tools/fleet_simulation.py` builds the family in a temporary folder (every copy of `files/` rendered with the name of its repository and a lock written as `docs/LOCK_FORMAT.md` says), injects the faults the checks know (a hand edit, a deleted copy, a file the lock does not list, a new version of the set, a lock that cannot be read, an action that is not pinned, a workflow on `pull_request_target`) and reports what a night of the comparison would. 19 tests (`tests/test_fleet_simulation.py`) run the scenarios; when URTC-DOCS is next to this repository they also check that its `urtc_docs.devtools_lock` gives the same findings. The manifest says `evidence: simulator`; the repositories of the family have not moved to the lock yet, so the physical test (a real `sync_repo_tools.py --apply` over the family and a quiet night) stays pending (see `docs/TAKING_THE_SET.md`).

- **The status check knows a white light for a line that does not apply:** white is accepted only where nothing applies (the hardware line of a repository that says `hardware_bound` is false) and is refused on software, tests and documentation lines; green on the hardware line of a repository with no hardware is refused. The check and its tests are the same in A.R.M.O.R.

## [0.0.6] - The shared set carries the current host test executor and the limits of the dashboard notice

- **The shared set carries the current host test executor and the limits of the dashboard notice:** `files/tools/run_host_tests.py` is the copy the main repository improved (the static analysis no longer reports the loops that are meant never to return), and the notice workflow has a time limit and a concurrency group; the lock of each repository and the registry hold the new hashes.

- **The Related Projects section follows the shared texts of the documentation repository:** the programs are called the same way in every language (tester, updater, Web Studio) and the rate limit of the gateway is a frequency, never a bit rate.

## [0.0.5] - The shared document policy check is refreshed: tools/_doc_policy.py and tools/ci_validate.py are the current copies, which also fail when a build script changes a version and when a script switches into a virtual environment instead of... (and 1 more change)

- **The test counter and the status lights are tested at their edges:** how the counter reads the output of pytest, vitest, unittest, ctest, cargo and node (with failures and errors, several runners in one output, and output that says nothing), the kind of each label, the status table read, limited and rewritten (an escaped pipe, a code fence, a table with no rows) and the ceiling of each light by maturity, tests, workflow, evidence and the state of the last run.

- **The check of versioned file names is tested:** every shape of name that comes from an untranslated Windows path (a colon, the character a drive colon turns into, a folder named like a drive, a user profile folder at the root in any case), the names that must pass, and the check over a real temporary git repository.

- **The shared document policy check is refreshed:** `tools/_doc_policy.py` and `tools/ci_validate.py` are the current copies, which also fail when a build script changes a version and when a script switches into a virtual environment instead of running its python directly. The build script only reads the project version (raise it with `bump_version.py`).

- **The shared set carries the current document policy:** `files/tools/_doc_policy.py` is the current copy, the tooling registry holds its hash and the lock of each of the eleven repositories names it, so the set and every repository that takes it agree again.

## [0.0.4] - The manifest says which version of the shared contracts it needs: mincommon in urtc.project.json is the oldest version of URTC-COMMON among the copies this repository carries, the value the updater compares with what is... (and 4 more changes)

- **The manifest says which version of the shared contracts it needs:** `min_common` in `urtc.project.json` is the oldest version of URTC-COMMON among the copies this repository carries, the value the updater compares with what is installed (a warning only). `tools/min_common.py` of URTC-COMMON checks it and a new copy brings it up to date.

- **More tests for the set tool, the registry and the workflow comparison:** the commands of the set, a copy that is missing, changed or in a different line ending, every shape problem of a registry entry, a source that is gone or whose hash is stale (and the update that repairs it), and the security findings, the drift and the exit codes of the workflow comparison on temporary repositories. The suite has 95 tests.

- **The repository check compares the manifest with what can be computed:** `tools/ci_validate.py` now also runs the shared `tools/sync_manifests.py` offline, which compares the shipped version, the newest released heading of this changelog, the presence of tests and the claimed level of evidence with the manifest. It is part of the shared set of tools, so the copy is pinned by the lock.

- **The shared set carries `tools/sync_manifests.py`:** the check of a manifest against what can be computed about its repository is the same file in the three families and is registered in the tooling registry.
- **The tests of this repository are held to a coverage floor:** the CI measures the code the repository owns (`tools/devtools_set.py`, `tools/tooling_registry.py`, `tools/workflow_templates.py`; 92 percent measured) and fails under 85 percent; the files of the set are left out of the measure because they run, and are tested, in the repositories that carry them (`[tool.coverage.run]` in `pyproject.toml` lists them).

## [0.0.4]

- Build version synchronized with `urtc.project.json` and the repository-native version source.

## [0.0.3] - The full build check compiles only on CI or when allowed: for the stacks that compile (rust, go, android, flutter, firmware-c), tools/buildtest.py asks tools/localbuild.py first (or the same rule inline when a repository has... (and 3 more changes)

- **The full build check compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` asks `tools/local_build.py` first (or the same rule inline when a repository has not taken the helper) and prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The light check (`--check`) and the Python, Qt Quick and node stacks are not locked.

- **The host C suites compile only on CI or when allowed:** `tools/run_host_tests.py` asks `tools/local_build.py` first and says SKIPPED (exit status 2) on a plain PC; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may.

- **The build check of the repository is one text for the whole family, with a light mode that CI runs:** `tools/build_test.py` is the same file in every repository of the family (taken from the shared set); what used to differ between its seven variants is data in an optional `tools/build_test.json`. `python tools/build_test.py --check` looks at the manifest, the stack and the files the full check needs and compiles the Python sources, builds and runs nothing, and the baseline step of the workflow now runs it.
- **`tools/workflow_templates.py` compares the workflows of the repositories that sit side by side:** it checks that every third-party action is pinned to a commit hash, that every workflow has a top-level `permissions:` block and none runs on `pull_request_target`, and it reports the copies of one workflow that differ (after comments, schedules and repository names are removed) and every action pinned to more than one hash. `--strict` makes a drift fail too.

## [0.0.2] - The set shared by the family has the host-test executor, three more files, a composite action for the baseline steps and a registry of the shared tooling, and its CI runs a type check

- **The executor of the host tests of the firmware is in the set** (`tools/run_host_tests.py`, with the data file `tools/host_tests.json` that each repository keeps itself): ctest where cmake is installed, direct compiler calls elsewhere, sanitizers, static analysis, coverage floor and the run through WSL. It is carried by the three firmware repositories of the family and registered as an ecosystem file in the registry (the other families test their firmware another way).

- **Three more files in the set, and one text for the version bumper** (`test.sh`, `test.bat`, `tools/universal_readme_check.py`; `bump_manifest_version.py` finds the manifest of its family by name and carries the native-file rules of the HYDRA-UMC family, so URTC and HYDRA-UMC share one text). The registry lists them and `status_lights.py` and `_doc_policy.py` now say why they stay different between the families.

- **A composite action for the baseline steps of every workflow** (`files/.github/actions/urtc-baseline/action.yml`, one more file of the set, with its lock and the check of drift): set up Python, validate the project (`tools/ci_validate.py`) and compile the Python sources, written once instead of in the ten workflows. A repository checks itself out and calls it with `uses: ./.github/actions/urtc-baseline`; what is its own stays in its workflow. It was tried in one repository first.

- **A registry of the tooling the families share** (`tools/tooling_registry.json` and `tools/tooling_registry.py`): for each shared file, where URTC, HYDRA-UMC and A.R.M.O.R. keep their source, whether the text is the same in them (as it is, or apart from the banner) or belongs to the family, why, and the SHA-256 of the URTC source. `check` fails when the registry and `files/` disagree, and, with the repositories of the other families next to this one, when two sources that must be equal differ; `report` counts how many repositories of each family carry the same text as the source; `update` writes the hashes. Nothing is written to another repository.

### Changed
- The CI now runs a type check (`mypy`, pinned) over the tools and the tests of this repository; the copies of the shared picture tools, which are not edited here, are left out of it (a `[tool.mypy]` section in `pyproject.toml` says so).
- The status-light check states in every `zip()` whether its lengths must match, so the copy each repository carries is clean for the stricter linter of the other families; the behaviour is the same.

## [0.0.2]

- Build version synchronized with `urtc.project.json` and the repository-native version source.

## [0.0.1]

### Added
- The shared repository tools as a versioned set: the canonical copy of the documentation-policy check, the README-parity check, the check for versioned files named like a Windows path, the picture generators of the README (architecture and repository structure), the live panel of the build and test scripts, the manifest version bumper, the status-light check and the notice to the central dashboard (`files/`).
- `tools/devtools_set.py`: lists the set with the SHA-256 of each file and checks that the copies this repository carries itself are the canonical files.
- `tools/devtools.lock.json`: the lock this repository carries like any other, written by `tools/sync_repo_tools.py` of URTC-DOCS (the version of the set and the SHA-256 of each file).
- Documentation of the lock format, of how a repository takes the set and of how a new version of the set is made (`docs/`).
- README in eight languages, repository check, tests and the CI workflow.
