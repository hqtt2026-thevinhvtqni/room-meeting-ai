# WP-CO-05 R-04 — Native Win10 Ancestor Acceptance Readiness

Status: NOT READY — EXECUTION BLOCKED ON RUNNER TRUST REVIEW AND AUTHORIZED LOCALSYSTEM CONTEXT
Date: 2026-12-10
PR #100 acceptance source commit (includes hardened runner): 1e41a6549b075a648fea7f72741ec138f96cc137
OS target: Windows 10 Pro 22H2, build 19045

## 1. Purpose and exact scope

The guarded runner scripts/work70/run_r04_ancestor_acceptance.ps1 invokes only tests/test_w14_r04_windows_ancestor_acceptance.py. It does not install a service, create an account, elevate, change privileges, or modify an existing service.

The native test fixture creates temporary directories beneath the process temp directory, applies the test broker-namespace DACL to the temporary broker leaf, creates synthetic restricted W14/worker impersonation tokens from the LocalSystem test process token, and exercises:
- held ancestor/leaf handles block rename while pinned and allow rename after close;
- reparse-point rejection at each tested broker depth;
- concurrent ancestor rename/substitution attempts while handles are pinned;
- positive identity-query error propagation and confirmed non-SYSTEM skip behavior.

The tests clean up their temporary trees. They do not intentionally alter the user's project folders or an installed service.

## 2. Mandatory runner guards

The runner requires all of the following before pytest:
1. OS build exactly 19045.
2. Current process User SID exactly S-1-5-18 (NT AUTHORITY\SYSTEM).
3. RepoRoot is the exact Git root.
4. HEAD exactly equals the supplied ExpectedCommit.
5. Git worktree is clean.
6. Python executable and required test/source files exist.

If any guard fails, it writes BLOCKED metadata and exits 90. It does not attempt elevation or identity switching. A confirmed non-SYSTEM process is not allowed to run the native tests as if it were SYSTEM.

## 3. Invocation template — do not run from an ordinary Administrator shell

Only after an already-authorized isolated LocalSystem process is available and a clean checkout of the exact PR #100 commit is prepared:

~~~powershell
$RepoRoot = "<absolute path to clean PR #100 checkout>"
$PythonExe = "<absolute path to that checkout's Python 3.12 executable>"
$EvidenceDir = "<separate evidence output directory>"
$ExpectedCommit = "1e41a6549b075a648fea7f72741ec138f96cc137"
& "$RepoRoot\scripts\work70\run_r04_ancestor_acceptance.ps1" -RepoRoot $RepoRoot -PythonExe $PythonExe -EvidenceDir $EvidenceDir -ExpectedCommit $ExpectedCommit
$LASTEXITCODE
~~~

The placeholders must be replaced only after the exact checkout and already-authorized execution identity are independently verified. Do not use the stale PR #99 acceptance checkout as if it were PR #100. Do not obtain SYSTEM by installing tools/services, creating scheduled tasks, changing account privileges, or modifying the primary PC as part of this task.

## 4. Evidence required for a valid result

Retain all three runner outputs:
- timestamped transcript;
- JSON metadata containing OS/build, identity name/SID, exact Git commit, clean-worktree result, Python version and runner result;
- JUnit XML with test counts, skips, failures and errors.

A valid native PASS requires build 19045, process primary-token SID S-1-5-18, exact expected commit, clean worktree, pytest exit code 0, and all seven required acceptance test cases present exactly once with no skip, failure, or error in JUnit XML. The runner fails closed if JUnit is missing, a required native test is absent, or any required native test is skipped. In particular, inability to create a symlink/reparse fixture means the reparse acceptance remains BLOCKED, not PASS. Record actual Windows error codes for rename/reparse outcomes. The runner's PASS result is therefore stronger than pytest exit code alone.

## 5. Scope limitations

Even a successful run proves only the native ancestor-walker/handle-pinning tests in this file. It does not prove:
- production broker service identity or service SID provisioning;
- broker positive effective access or a complete approved DACL matrix;
- race-free snapshot materialization and sealing end-to-end;
- restricted primary worker token creation/provenance in production;
- suspended process creation, Job Object assignment/limits or descendant teardown;
- lease persistence, broker crash/restart recovery or W14↔W10 integration.

Those remain separate gates. Do not proceed to B2b.6 or B3 on the strength of this test alone.

## 6. Current disposition

- Hosted CI run 48444849116 on PR head 12278c53ceeacb279893b59fc9d32bf7831e027c: SUCCESS. Windows job parsed the hardened PowerShell runner and ran the general test suite (87 passed, 7 skipped); Ubuntu ran 84 passed, 10 skipped. The five native LocalSystem cases were skipped on hosted runners, so this is not native acceptance and did not execute the runner end-to-end.
- Native Win10 build 19045 / LocalSystem execution: NOT RUN.
- Runner hardening: process primary-token SID is now queried independently of thread impersonation; JUnit is inspected and PASS requires all five native test cases to execute without skip/failure/error. A pytest zero exit alone is insufficient. Windows hosted CI PowerShell AST parse succeeded; the five native tests remained skipped because the runner was not LocalSystem.
- Current known PC evidence from the prior session identified an ordinary Administrator/medium-integrity process, not S-1-5-18. This is historical evidence only; current session identity must be queried in the authorized test context.
- B2b.5 native acceptance: BLOCKED pending an already-authorized isolated LocalSystem context and exact clean PR #100 checkout.
- R-04 remains BLOCKED / NOT PASS; W14 HTTP 503 and G1 remain CLOSED.

## 2026-12-10 follow-up — acceptance runner validation boundary

- PR #100 head is `be69a73d16f3b2b0fad9ae0d23c79e95154ff252` (OPEN / DRAFT / UNMERGED).
- Workflow `48444849116` ran on prior code head `12278c53ceeacb279893b59fc9d32bf7831e027c`: Windows PowerShell AST parse SUCCESS; Windows test suite 87 passed / 7 skipped; Ubuntu 84 passed / 10 skipped. The five LocalSystem-only native tests were skipped on both hosted platforms.
- The hosted workflow does NOT invoke `run_r04_ancestor_acceptance.ps1`; it parses the script, tests the JUnit helper and runner wiring, then runs pytest directly. Consequently the runner's process-primary-token guard, exact-commit/clean-tree guards, and metadata PASS/BLOCKED transitions have not been executed end-to-end in CI.
- The seven configured required test names were statically cross-checked against the seven acceptance test function names. This only proves name consistency.
- Closed on 2026-12-10: deterministic Windows-hosted fixtures now exercise the shared JUnit gate for all-pass, missing, duplicate, skipped, failure, error, malformed XML, and missing file. A separate CI assertion verifies the native runner binds, preflights, and dot-sources that exact helper. See workflow 48446901302. This closes the JUnit logic/wiring test gap, but not end-to-end execution of the native runner under LocalSystem.
- No workflow run was returned for the documentation-only head `be69a73...`; the previous successful run remains attached to code head `12278c53...`. Do not attribute that run to the later documentation commit.
- Native Win10 19045 LocalSystem execution remains NOT RUN. B2b.6/B3 remain not started; R-04 BLOCKED / NOT PASS; HTTP 503 hard gate and G1 CLOSED.
## 2026-12-10 follow-up — JUnit gate isolated and exercised

- The runner's post-pytest JUnit validation was extracted into `scripts/work70/r04_junit_gate.ps1` and the native runner now calls that same function after pytest exit 0. The runner still checks Win10 build 19045, process primary-token SID S-1-5-18, exact expected commit, clean worktree, and required source files before executing tests; no bypass flag was added.
- Added `scripts/work70/test_r04_junit_gate.ps1`, a synthetic-fixture test for: all five required tests present and passing; one missing; duplicate; skipped; failure; error; malformed XML; and missing JUnit file.
- Workflow now runs this deterministic PowerShell gate test on Windows hosted CI, in addition to parsing the native runner and running the R-04 pytest suite.
- Workflow run `48446104797` on PR head `a721e55ba8edec88dcaccca1634047159680330f`: Windows job `148810029995` SUCCESS; Ubuntu job `148810030127` SUCCESS. Windows log confirms all eight fixture assertions passed; pytest 87 passed / 7 skipped. Ubuntu pytest 84 passed / 10 skipped.
- This closes the source-level test gap for the JUnit gate behavior. It does not execute the native LocalSystem acceptance runner; five native tests remain skipped on hosted runners. No Win10 19045 / process-primary-token SYSTEM evidence is produced.
- PR #100 remains OPEN / DRAFT / UNMERGED. Native B2b.5 remains NOT RUN / BLOCKED; B2b.6 and B3 remain not started; R-04 BLOCKED / NOT PASS; W14 HTTP 503 hard gate and G1 CLOSED.
## 2026-12-10 follow-up — native runner JUnit dependency wiring fix

- Deeper source review found the runner dot-sourced `$junitGateFile` after pytest but did not define or preflight that path. The PowerShell parser and standalone JUnit fixture tests could pass while a real native run would fail at the post-pytest step.
- Fixed `scripts/work70/run_r04_ancestor_acceptance.ps1` to bind `$junitGateFile` to `scripts/work70/r04_junit_gate.ps1` under the exact guarded RepoRoot and require that file to exist before Python/native tests start. No native guard was weakened.
- Extended `scripts/work70/test_r04_junit_gate.ps1` and workflow to assert runner wiring: path binding, existence guard, and dot-source call.
- Workflow run `48446901302` on PR head `1e41a6549b075a648fea7f72741ec138f96cc137`: Windows and Ubuntu jobs SUCCESS. Windows log explicitly confirms `PASS: native runner binds, checks, and loads the JUnit validator`; all eight synthetic JUnit scenarios PASS; PowerShell parser PASS; R-04 pytest 87 passed / 7 skipped. Ubuntu pytest 84 passed / 10 skipped.
- This closes the discovered source wiring defect and adds a regression check. Hosted runners are not LocalSystem; the five native OS acceptance tests remain skipped. This is not Win10 19045 native acceptance and does not authorize B2b.6.
- PR #100 remains OPEN / DRAFT / UNMERGED. Native B2b.5 remains NOT RUN / BLOCKED; B2b.6/B3 not started; R-04 BLOCKED / NOT PASS; W14 HTTP 503 hard gate and G1 CLOSED.
## 2026-12-10 follow-up — require the complete seven-test acceptance suite

- Source inventory confirmed `tests/test_w14_r04_windows_ancestor_acceptance.py` contains seven tests: two LocalSystem identity-guard tests plus five Windows-native ancestor/reparse/race tests. Earlier JUnit gating required only the five native cases; an unexpected skip in either identity-guard test could therefore have escaped the JUnit gate if pytest itself returned zero.
- Hardened the shared JUnit gate to require exactly seven total `<testcase>` nodes and each of the seven named acceptance tests exactly once, with no skip/failure/error. This also blocks unexpected extra test cases.
- The native runner's required list now matches all seven test functions exactly. A source reconciliation confirmed the seven function names and seven required names are the same set.
- Expanded synthetic JUnit tests to nine scenarios: all pass, missing case, duplicate case, unexpected extra case, skipped case, failed case, errored case, malformed XML, missing file. A first CI attempt exposed fixture expectation/count mismatch; corrected the fixtures and reran on final code head.
- Final workflow `48447843635` on code commit `1e41a6549b075a648fea7f72741ec138f96cc137`: Windows SUCCESS, Ubuntu SUCCESS. Windows: runner wiring PASS; all nine synthetic scenarios PASS; PowerShell parser PASS; pytest 87 passed / 7 skipped. Ubuntu pytest 84 passed / 10 skipped.
- Hosted Windows is not LocalSystem and the five native OS tests still skip. The two identity-guard tests execute in hosted CI, but this is not native Win10 19045 acceptance. No native pass is claimed.
- This exact code commit supersedes the previous native acceptance pin. Any future authorized run must use `1e41a6549b075a648fea7f72741ec138f96cc137` as ExpectedCommit.
## 7. Security stop identified before privileged execution — 2026-12-10

Source review of the current runner found that the LocalSystem process accepts caller-supplied `-PythonExe` and executes it directly (`& $PythonExe -m pytest`) after only checking that the path exists. The runner does not authenticate the interpreter binary, its publisher/signature, hash, installation provenance, or the Python environment/dependency set. Therefore the current runner can execute an arbitrary supplied interpreter and its import/dependency code as LocalSystem. The clean Git worktree and pinned source commit do not authenticate this external executable.

The runner also accepts caller-supplied `-EvidenceDir` and creates it with `New-Item -Force` before validating the complete execution context; it does not establish that the output directory and its ancestor path are protected from untrusted replacement/reparse traversal. Transcript, JSON metadata, and JUnit output are written by the privileged process.

**Disposition:** do not invoke this runner from a LocalSystem context yet. This is a source-level privilege-boundary finding, not proof of exploitation. Before native acceptance, define and implement a trusted runtime policy (approved interpreter provenance/hash/signature plus controlled dependency environment) and a protected evidence-directory policy (pre-provisioned trusted directory, no unsafe reparse/ancestor path, explicit ACL/ownership expectations). Add regression tests for rejection of unapproved runtime and unsafe evidence paths, then hosted CI validation. Do not solve this by weakening the SYSTEM/build/commit/clean-tree guards or by creating a new SYSTEM context.

Until that work is completed, native B2b.5 remains BLOCKED even if an authorized LocalSystem process becomes available. B2b.6/B3 remain prohibited.

## 2026-12-10 follow-up — reconcile privileged runner source against prior finding

A fresh fetch of the current PR #100 branch shows that the earlier caller-controlled `PythonExe` / `EvidenceDir` runner is no longer the current source. The current `scripts/work70/run_r04_ancestor_acceptance.ps1` is deliberately inert: it accepts no parameters, performs no filesystem writes, launches no child process, emits an explicit BLOCKED diagnostic and exits 90. The companion `test_r04_runner_fail_closed.ps1` checks that prohibited caller-input and execution tokens are absent, launches the inert script, and requires exit 90 plus the BLOCKED diagnostic.

This means the immediate arbitrary-interpreter / caller-selected-evidence-path execution path is **removed by disabling the privileged runner**, not solved by a trusted runtime or protected evidence-root implementation. The runner is not usable for native acceptance. Do not describe trusted interpreter provenance or protected evidence-root policy as implemented.

Current hosted workflow run `48541707104` on PR head `e3477564ad924aad2ab1e278450a8743f8b913c0`: Windows and Ubuntu jobs both SUCCESS. Windows completed PowerShell parse, synthetic JUnit gate fixtures, fail-closed runner assertion, and R-04 regression suite. Hosted CI does not execute the runner as LocalSystem and does not provide Win10 build 19045 native evidence.

Required future work before re-enabling any privileged runner:
1. Define an independently approved interpreter/runtime provenance policy, including exact executable identity/hash/signature and dependency environment.
2. Define a pre-provisioned protected evidence-root policy, including ancestor no-reparse traversal, ownership, DACL and handle-bound creation.
3. Bind runner inputs to authenticated machine policy or remove caller control entirely; verify exact runtime and evidence-root identities before privileged execution.
4. Add negative tests for runtime substitution, dependency substitution, unsafe/reparse evidence ancestors, output replacement and crash/partial evidence.
5. Obtain independent review and explicit authorization before any privileged native execution.

Until then, the runner remains intentionally inert and native acceptance remains NOT RUN / BLOCKED. No service/account/privilege/ACL/registry/key/TPM changes, native execution, merge, deployment or gate transition occurred.
