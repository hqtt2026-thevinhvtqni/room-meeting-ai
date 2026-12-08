# WP-CO05 — VI BUILD JOURNAL / TAKEOVER

Date: 2026-12-09  
Role: VI | CODER / BUILD OWNER  
Workstream: W70 / WP-CO05 — Security Gates 0–3

## Authority and boundaries

Vi continues implementation from Ka's execution pack under Xu's independent architecture review.

- W10 source changes are isolated on candidate branch `wp-co05/gates-0-3-vi-candidate-20261209`.
- W10 `main` was not modified.
- W14 `work/wp-co05-r04-build-20261208` was used only for this journal update; no W14 execution semantics were changed.
- No PC checkout, running process, service, policy, firewall, registry or credential was touched.
- No execution API was called; no merge, deploy, release or Gate 4 work occurred.

## Verified baseline

The six W10 source blob hashes recorded in the Ka Execution Pack match the exact Computer-Agent `main` source at base commit:

`b8520f2dab13b56ed2b0e97160d80256ebe9e7af`

## Candidate implementation

Repository: [Computer-Agent](https://github.com/hqtt2026-thevinhvtqni/Computer-Agent)  
Candidate branch: [wp-co05/gates-0-3-vi-candidate-20261209](https://github.com/hqtt2026-thevinhvtqni/Computer-Agent/tree/wp-co05/gates-0-3-vi-candidate-20261209)

Latest handoff documentation commit at journal update: `0fa2cc62f4c54452cc2bb3f1e37cbf1cc21cd05a`.  
Latest code/workflow checkpoint before handoff refresh: `9ce2005f3039c95211d9c7b44990446541f37ea9`.

### Completed candidate corrections

1. Windows process-tree harness: corrected argv positions for `python -c`; checks three unique PIDs, confirms each process alive before Job close, then waits for each to terminate. Commit `48d6cafb6908501d76e14fccfbf8ce575c10eb95`.
2. SHA-256 generator: refuses dirty working tree/index and wrong branch; records branch, source commit, Git blob, file size and SHA-256. Commit `11e11bb7218519c5baecb80d432743e16bec058e`.
3. Job Object primitive: fixed query DWORD type scope defect found during source review. Commit `7577bf35df58a2564876a585001d5596df5348dd`.
4. Legacy browser bypass: candidate copy of `05_TEST/e2e_real_browser.py` now exits BLOCKED before starting its local HTTP listener or Playwright browser. Commit `cfa4648964167de8414754052810cc99b6e69ca6`.
5. Candidate CI: added an assertion that the legacy real-browser script remains fail-closed. Commit `9ce2005f3039c95211d9c7b44990446541f37ea9`.
6. Handoff: reconciled commit checkpoints and recorded the candidate source inventory and Gate limitations. Commit `fe10d43263e75e3d629a911830758410ba8c6f22`.

Detailed handoff: [WP-CO05 Vi Candidate Handoff](https://github.com/hqtt2026-thevinhvtqni/Computer-Agent/blob/wp-co05/gates-0-3-vi-candidate-20261209/WP-CO05_VI_CANDIDATE_HANDOFF_GATES_0_3_20261209.md).

## Source inventory findings

Candidate repository inventory covered root entries, `00_ROOT`, `03_ARCHITECTURE`, `04_CODE`, `05_TEST`, `06_EVIDENCE`, `07_RELEASE`, `08_DASHBOARD` and `.github/workflows`.

- `04_CODE/agent_api.py` is the only HTTP listener implementation found under `04_CODE`; it is health-only and has no execution imports.
- `05_TEST/e2e_real_browser.py` was an independent direct execution/browser-launch path; it is now fail-closed on the candidate.
- `agent_runtime.py` and `browser_adapter.py` remain in source for compatibility, but candidate HTTP and E2E entrypoints no longer invoke them.
- The separate legacy workflow `.github/workflows/real-browser-e2e.yml` still targets the old `work-10-sandbox-handoff-20261006` branch; manual dispatch on the candidate reaches the guarded script and exits BLOCKED.
- External service definitions, packaging, deployment configuration and runtime listeners outside this repository are not yet independently verified.

## CI evidence

- Run #27 / ID `48183358746`: head `7577bf35df58a2564876a585001d5596df5348dd`; SUCCESS. Compile, 14 WP-CO05 tests, Work 10 offline regression and HTTP boundary check passed. Windows harness syntax-check only.
- Run #28 / ID `48183501324`: head `cfa4648964167de8414754052810cc99b6e69ca6`; SUCCESS. Compile, 14 WP-CO05 tests, offline regression and HTTP boundary check passed. It included the legacy E2E fail-closed source but preceded the additional CI assertion at `9ce2005`.
- Run #30 / ID `48183612498` — head `fe10d43263e75e3d629a911830758410ba8c6f22`; SUCCESS. It tested the refreshed handoff together with the HTTP and legacy-browser fail-closed assertions. Compile, 14 contract tests, Work 10 offline regression and both static boundary checks passed. The latest candidate commits after this run (`664943c`, `0fa2cc6`) are documentation-only CI evidence/formatting updates.

All listed CI is Linux. No Windows process-tree test has been executed.

## Gate status — not accepted

| Gate | Status |
|---|---|
| Gate 0 | IMPLEMENTED-UNVERIFIED — external deployment/listener evidence remains missing |
| Gate 1 | IMPLEMENTED-UNVERIFIED — strict parser only; no authenticated Grant or replay store |
| Gate 2 | BLOCKED — browser execution disabled |
| Gate 3 | IMPLEMENTED-UNVERIFIED / Chromium integration BLOCKED |
| Independent Windows Test Expert | NOT RUN |
| SHA-256 manifest | NOT GENERATED |
| Gate 4 — Named Pipe | NOT AUTHORIZED |
| VS1 execution | NOT AUTHORIZED |
| Execution Gate | CLOSED |

## Next work

1. Verify final candidate CI on the handoff commit.
2. Continue safe investigation of Playwright Chromium suspended-launch integration; if unsupported, preserve fail-closed behavior.
3. Obtain independent evidence for external service definitions, startup scripts and runtime listeners.
4. Run the corrected process-tree harness only on the approved isolated Windows Execution Host.
5. Generate the SHA-256 manifest only from a clean checkout of the finalized candidate branch; the generator exists, but the actual manifest does not.

No Gate will be marked PASS from Linux CI, static inspection or self-review alone.

[KÝ: VI | CODER]
