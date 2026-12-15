# Work 28 — Co Continuation Source Review
Date: 2026-12-15 (GMT+07)
Owner: Co / Execution Owner
Classification: SOURCE-TRACED / CANDIDATE CI VERIFIED / NOT RUNTIME ACCEPTED
Branch: `co/w28-completion-integration-20261215`
Candidate baseline: `b065a335e99af8bdfaf14b713ba63aa1c12f02d7`
Work 28 base: `work/28-mcp-tooling-platform` at `a07ceae5f702faf20ca7deefb91b2b5477c7a7f7`

## 1. Exact-SHA CI evidence
GitHub Actions run `49222506921` — “Work 28 Automatic E2E Gate” — completed with conclusion `success` on exact candidate SHA `b065a335e99af8bdfaf14b713ba63aa1c12f02d7`.
Jobs inspected:
- `unit-regression-tests`: compile Work 28 and execution packages; run Work 28 unit/regression tests and full Work 28 pytest suite on exact triggering SHA — success.
- `execution-host-lifecycle-linux` — success.
- `execution-host-lifecycle-windows` — success.
- `Build and retest exact-SHA Work 28 source artifact`: build immutable exact-SHA archive, verify extracted artifact, retain source archive/checksum/test log — success.
- `automatic-e2e-gate-report` — success.
Artifacts listed by the run:
- `work28-source-artifact-327919e0d4b48399e216363bdb289e6e31b780cf`, SHA-256 `d1ac878035e029c43cd2c5c373bea7abf23358c182c2237999aef74f505f6806`, 2,430,421 bytes, expires 2026-12-28.
- `work28-auto-e2e-report-49222506921`, SHA-256 `7a7b6dbf08e9dfe50f302981507023dd277ca91341266a72a203b0595de84abe`, 745 bytes, expires 2027-01-13.
Interpretation: this is positive exact-SHA candidate CI evidence. It is not proof of the user's local Windows runtime, live MCP :8030 registration, Core :8000 upload authority, native Windows Sandbox backend, or release acceptance.

## 2. F01 — filesystem boundary
Inspected candidate sources:
- `04_CODE/sandbox_upload_fs_backend_posix_v1.py`, blob `684e5f4ce8110f938ef9c315333ff2c87edb1d8d`.
- `04_CODE/sandbox_upload_posix_adapter_v1.py`, blob `9798f2e038b9f17f759c39c7dd123325355a1f9c`.
Both are explicitly POSIX/dir_fd/no-follow implementations. Their module contracts state Windows is unsupported/denied and require a pre-provisioned trusted Sandbox root plus separately provisioned protected lock directory. No native Windows handle-relative backend is delivered in this candidate. F01 remains BLOCKED for ROOM-HOP Windows deployment; do not enable upload on Windows.

## 3. F02 — upload lifecycle
Candidate includes isolated SQLite Ledger V2, intent-first BEGIN, CHUNK, ABORT/recovery and durable publish primitives. The module docstrings explicitly state there is no complete service wiring/Core call/MCP registration. CI proves the tests in the candidate suite passed on this SHA; it does not establish deployment or integration with the live Sandbox service. F02 classification: candidate implementation with exact-SHA CI; integration and local runtime acceptance remain open.

## 4. F03 — Core upload authorization
Canonical Work28 base source reviewed:
- `core/execution_authority/authority.py`, blob `bfb052fed0fde69767dd219f17a0b14ae6383560`: generic Work/purpose grant, service identity, expiry/revocation; no upload-specific mapping/version, byte/quota scope or dedicated one-time finalize capability.
- `core/execution_authority/http_server.py`, blob `6363c277ce410d3f5465f449b730199e06e5024c`: separate HTTP server; default port 8001; generic execution-grants and execution-runs routes only. This is not proof of an upload authority route mounted in Core :8000.
- `04_CODE/sandbox_upload_finalize_permit_store_v1.py`, blob `f484afc3fd9178b9282db3e7114770da4986dac1`: isolated SQLite persistence primitive; its own docstring says it does not authenticate principals, issue Core grants, authorize operations, or register tools.
F03 remains BLOCKED until a dedicated Core-owned upload capability/authorization surface and one-time finalize consumption path are implemented, tested and mounted through the canonical Core :8000 composition.

## 5. F04 — MCP registration
Inspected:
- `04_CODE/mcp8020_unified_registry_v1.py`, blob `39cf675496568dbce42060ae0870a91da54f80da`: explicitly a legacy MCP :8020 registry; expected names do not include `sandbox_upload_begin_v1`, `sandbox_upload_chunk_v1`, `sandbox_upload_finalize_v1`, `sandbox_upload_abort_v1`.
- `04_CODE/mcp_tool_registration_v1.py`, blob `b9f306c9e4765117af517be578139faabe8bab01`: registers runtime, sandbox, GitHub and optional discovery providers; no upload provider or four upload handlers.
Neither file proves or supplies registration on the intended Build MCP :8030. F04 remains BLOCKED.

## 6. Branch and PR boundaries
- PR #108 remains OPEN / DRAFT / review-only; no merge performed.
- Co continuation branch was created from exact PR candidate SHA. Git compare reports 71 commits ahead and 0 behind relative to `work/28-mcp-tooling-platform`; this is inherited candidate history, not 71 new Co implementation commits.
- No canonical branch mutation, merge, runtime activation, service restart, or upload test was performed by this review.

## 7. Next execution order
1. Preserve the exact-SHA CI artifact and candidate lineage.
2. Obtain one-time read-only PC intake to identify actual local repository HEAD, :8000/:8030/:8031 processes and service identities; do not touch quarantined :8020.
3. Implement native Windows handle backend and trusted-root/lock-root provisioning only after the actual Windows runtime boundary is identified.
4. Implement Core-owned upload capability and atomic one-time finalize authorization on the canonical Core composition; add negative/revocation/concurrency tests.
5. Implement dedicated four-tool upload provider and register it only on the verified Build MCP :8030 server.
6. Run exact-SHA CI, Windows-native tests, live list_tools parity, end-to-end binary upload/download SHA-256, crash/restart, revocation and quota tests.
7. Request independent QA; only then consider release gate.

## 8. Gate
F01 BLOCKED; F02 CANDIDATE CI PASS / INTEGRATION NOT ACCEPTED; F03 BLOCKED; F04 BLOCKED.
Execution Gate: CLOSED. Release: NOT RELEASED.


## 9. Live connected Build Gateway 8030 capability inventory — 2026-12-15
The connected ROOM-HOP 8030 MCP integration exposes exactly 17 tools in this session:
- sandbox_read
- list_meetings
- get_meeting
- get_transcript
- join_meeting
- start_meeting
- add_paste_to_meeting
- sandbox_create_work
- sandbox_list_works
- sandbox_read_probe
- sandbox_list
- sandbox_create
- sandbox_write
- sandbox_append
- sandbox_delete
- get_room_structure
- get_room_context

No exposed tool name or capability corresponds to upload BEGIN, CHUNK, FINALIZE or ABORT. This is direct evidence of the currently connected tool surface, not proof that no other unconnected server exists. Therefore F04 is BLOCKED for the connected Build Gateway until the correct runtime entrypoint/provider is identified and the four upload operations are explicitly registered. Do not infer that generic sandbox_write is a binary upload API or substitute it for the four-operation lifecycle.


## 10. Continuation branch status
Previous observed branch HEAD before this report reconciliation: `c40bade336da7e55ceb6d92d715ea26477417aad`. The branch compares ahead-only / 0 behind against `work/28-mcp-tooling-platform`; the ahead count includes inherited candidate history and Co documentation/evidence commits and changes as commits are added. It is not a count of new implementation commits. No Actions run was returned for the docs-only continuation updates; exact-SHA CI evidence remains run 49222506921 on candidate SHA `b065a335e99af8bdfaf14b713ba63aa1c12f02d7`, not the latest docs HEAD.


## 12. CI trigger and evidence boundary — 2026-12-15
Inspected `.github/workflows/work28-mcp-tooling.yml` at the current continuation branch. Its triggers are:
- `push`: only branch `work/28-mcp-tooling-platform`, and only when selected code/test/runtime paths change.
- `pull_request`: selected Work 28 code/test/runtime paths.
- `workflow_dispatch`: configured in YAML.

The connected GitHub tool inventory in this session exposes workflow/run reads and rerun-failed-job operations, but no workflow-dispatch action. Therefore the Co continuation branch's documentation-only commits do not automatically produce a new run. The existing green run 49222506921 is exact-SHA evidence for candidate `b065a335e99af8bdfaf14b713ba63aa1c12f02d7` only. It is not evidence for continuation HEAD `20e18506603d9942e0aefeaf685624a3d918ba74`, nor for live Core/MCP runtime acceptance. No duplicate PR was opened solely to obtain a workflow trigger; PR #108 remains the existing review-only candidate PR.

**Disposition:** CI evidence boundary documented; no false PASS propagation; execution gate remains CLOSED.


## 13. F02 BEGIN recovery lock-key revalidation — 2026-12-15
Source hardening committed on Co continuation branch. In `recover_prepared_begin_intent_v4`, the first ledger read is used to derive the per-principal/Work/idempotency serialization lock. After acquiring that lock, the function now rereads the PREPARED row and rejects if `principal_id`, `canonical_work_id`, or `idempotency_key` differs from the pre-lock snapshot. This closes a TOCTOU gap where recovery could otherwise proceed while holding a lock derived from a stale authority tuple.

A static regression guard was added to assert the locked reread → tuple revalidation → fresh Core authorization ordering. This is a source-level test addition only; it has **not** been executed in CI or on local PC in this turn. No runtime/Windows/F01 acceptance is claimed.

Commits: code `c9ed4a1daad529e39ea70329eb5bc6451f493932`; test `019f47383781a13bc11ef70035be67482ddbb920`; current branch HEAD observed: `019f47383781a13bc11ef70035be67482ddbb920`. F02 remains candidate-only; Execution Gate CLOSED.


## 14. F02 CHUNK cursor forward-progress hardening — 2026-12-15
Source review found a cursor-corruption edge case in `SQLiteUploadLedgerV2.accept_chunk`: after all declared chunks were accepted, a zero-length extra chunk could satisfy the previous geometry check (including for an empty upload), increment `next_index` beyond `chunk_count`, and leave a session that could no longer satisfy FINALIZE's completeness check. The method now requires positive chunk length and rejects any CHUNK once `next_index >= chunk_count`. Empty uploads therefore use zero CHUNK calls and proceed directly to FINALIZE after the service verifies the empty-content digest.

Added a regression assertion to the Ledger V2 store contract test: an extra zero-length chunk after the declared chunks is rejected. The source/test were read back from GitHub after commit to verify the patch text is present. The test has **not** been executed in CI or on PC in this turn; this is not runtime evidence.

Commits: code `48677bbe3b03b5ec12c028aec62e83c74458a508`; test `d99e3e45b5d8d842ab3cfdb7031a71d0a80f39b5`. Current continuation HEAD at readback: `d99e3e45b5d8d842ab3cfdb7031a71d0a80f39b5`. F02 remains candidate-only; Execution Gate CLOSED.


## 15. F02 BEGIN destination-locator authority binding — 2026-12-15
Source audit found that `commit_begin_intent` checked the session's destination parent/leaf fields only for presence, while the authorized intent carried a separate `destination` string. The persisted pair is consumed by the filesystem publication adapter, so a mismatched pair could make the actual publish target diverge from the authorized destination even though the session was bound to the intent's other fields. Hardened session commit to reject absolute paths, backslashes, empty/dot/dot-dot parent components, invalid leaves, and any normalized parent/leaf pair that does not exactly equal the intent's authorized destination. The transaction fails before the session becomes visible; the PREPARED intent/quota reservation remain intact for controlled recovery.

Added regression tests for destination leaf substitution and parent traversal, asserting no session is created and quota remains consistent. GitHub readback verified source and both test names/content. Tests have **not** been executed in CI or on PC; no runtime PASS claimed.

Commits: code `ad3720778c02af18fa5c121d5423dc75f8a2eb76`; tests `3eadaf2235a79916dfc69f3c4fcb3eeec3a469bb`. Readback HEAD: `3eadaf2235a79916dfc69f3c4fcb3eeec3a469bb`. F02 candidate-only; Execution Gate CLOSED.


## 16. F02 audit provenance gap — 2026-12-15

Read-only source review of `sandbox_upload_ledger_v2_store_candidate.py` and `sandbox_upload_handle_chunk_lifecycle_v2_store_candidate.py` identified a structural audit-provenance gap. The sessions table binds `grant_id`, `session_id`, `mapping_id`, `mapping_version`, `policy_version`, and `revocation_epoch`, but the append-only audit table stores only event/object, principal, canonical Work, destination, byte count, digest, outcome and timestamp. The shared `_audit()` writer does not persist the grant/session/mapping/policy/revocation tuple. Consequently a CHUNK_ACCEPTED or other lifecycle event is not independently self-describing with the authority snapshot that permitted it; relying on a later join to a mutable session row is weaker than an immutable event-time provenance record.

The CHUNK adapter does acquire a stable upload lock and calls a caller-supplied `load_and_authorize()` callback before filesystem mutation, but this source snapshot does not establish the callback's implementation or prove that the returned row and fresh Core authorization are atomically bound to the exact grant/session/policy/revocation tuple. No service composition or runtime proof was found in the inspected files.

Disposition: F02 remains candidate-only. Before integration, design a versioned, backward-compatible audit schema migration (do not silently mutate existing databases), pass an immutable verified authority context into lifecycle writes, and persist its identifiers/snapshot with each security-relevant event. Add tests for grant substitution, principal/Work mismatch, revocation-epoch change, and event provenance after session terminalization. No source patch or test execution is claimed in this audit turn.

## 17. F02 audit provenance V4 — 2026-12-15

Implemented a candidate-only schema revision for the SQLite upload ledger. SCHEMA_VERSION is now 4. Fresh databases create the seven additional audit columns (grant_id, session_id, mapping_id, mapping_version, policy_version, revocation_epoch, expires_at). A V3-to-V4 migration adds those columns transactionally while retaining existing audit rows and their sequence values; legacy rows remain explicitly NULL for fields that cannot be reconstructed. The append-only update/delete triggers remain in force. New audit writes require a complete authority tuple both in the Python writer and via a SQLite BEFORE INSERT trigger, and reject principal/Work identity substitution before insertion; all current ledger audit call sites now pass the tuple from the durable BEGIN intent or session row used by that transaction.

Added static contract tests for event-time tuple persistence, principal substitution rejection, database-level rejection of unbound audit inserts, and V3 migration preservation. The test suite has NOT been executed; no pytest, CI, or runtime PASS is claimed. GitHub readback confirms the source/test commits below and the changed schema/test assertions.

Important residual boundary: this patch records the authority tuple held by the ledger row at the time of the ledger transaction. It does NOT prove that the tuple was freshly re-authorized by canonical Core :8000, that the caller-supplied CHUNK authorization callback is bound atomically to this exact tuple, or that a changed Core revocation epoch is fetched before every mutation. That requires the next integration seam: pass a verified, immutable Core authorization result into each lifecycle ledger operation and compare every tuple field before filesystem/ledger mutation. F02 remains candidate-only; F03 remains BLOCKED; Execution Gate CLOSED; Release NOT APPROVED.

Source commits: aafda919fc083bfb8831940810b2200a83c6fa42; abort call-site correction cb80caa773999ae2aaae3542dc8b1bc64d68eeb6; database-boundary enforcement 44258a0d6852824e9ad345f986ad1e74560aa4fd. Test commits: 3b245c0e21ed1551cb9e7391ec1b1b96e757e8d0, a106cb9ca628a7fcbe0d75c8e7c35e1da5b69a22, 6b672f4e9709feb2e33d33cd050cbe9c2eefda05.

## 18. F02 verified-Core-context handoff gap — 2026-12-15

Follow-up trace of the current lifecycle bridge and CHUNK adapter confirms the remaining V4 provenance boundary is concrete, not merely a general integration concern:

- resolve_publish_plan_v2() calls authorize(row, finalize) and accepts only boolean True. It does not receive or retain the authority tuple returned by canonical Core; the later persist_finalizing, persist_published_identity, and persist_completed closures call ledger methods without an explicit authorization snapshot.
- recovery_authorization_v2() also treats authorization as a boolean and returns the stored ledger row. It does not return a verified Core tuple for the subsequent recovery write.
- write_chunk_locked_v2() receives a row from load_and_authorize() and passes only upload ID/index/offset/length/digest to ledger.accept_chunk(). The callback's result shape does not carry an explicit Core grant/session/mapping/policy/revocation tuple into the ledger transaction.
- Abort transition and terminal persistence similarly use ledger state without an explicit verified Core authority context parameter.

Therefore V4 now makes the ledger's stored authority tuple durable and prevents unbound audit inserts, but cannot by itself prove that each mutation used a fresh Core decision or the current revocation epoch. Do not interpret V4 as closing the authorization-binding gap.

Next implementation contract: authorization callbacks must return a typed, immutable verified context (not bool); validate its grant/session/principal/canonical Work/mapping ID+version/policy version/revocation epoch/expiry against the locked ledger row; pass that exact context into the ledger transaction; reject any missing field or mismatch before filesystem mutation and before state/cursor mutation. For CHUNK, the exact same context must be acquired while holding the stable upload lock and passed unchanged through accept_chunk. FINALIZE/ABORT/recovery must follow the same rule. Add tests for changed revocation epoch, grant substitution, principal/Work mismatch, and callback/context mismatch.

Disposition remains F02 CANDIDATE ONLY. No service composition, fresh Core binding, runtime acceptance, or test execution is claimed. F03 BLOCKED; F04 BLOCKED; Execution Gate CLOSED; Release NOT APPROVED.

## 19. F02 immutable Core authority-context handoff candidate — 2026-12-15

Implemented a typed immutable `VerifiedUploadAuthorityContext` contract carrying grant_id, session_id, principal_id, canonical_work_id, mapping_id, mapping_version, policy_version, revocation_epoch, and expires_at. It rejects incomplete/extra tuples, invalid numeric fields, expired contexts, and any mismatch against the locked ledger row. The object is frozen; the module explicitly documents that it is a transport contract and not a cryptographic signature. The callback producer must be the trusted canonical Core adapter.

Ledger V2 mutators `accept_chunk`, `transition_nonterminal`, `record_published_identity`, `complete_upload`, and `abort_upload` now require an explicit authority context and compare every field against the row read inside the SQLite write transaction before state/cursor/audit mutation. The audit event records that exact passed context, not a separately reconstructed caller value.

CHUNK now requires the callback to return exactly `{row, authority_context}` while holding the stable upload lock; it compares the callback row with a fresh `ledger.get(upload_id)` read and checks the typed context against that current row before opening/writing the staging file. The subsequent ledger transaction repeats the full tuple comparison before advancing the cursor.

FINALIZE obtains a fresh Core context for the initial plan and re-calls the operation-scoped authorizer immediately before each ledger mutation (UPLOADING→FINALIZING, published identity record, and completion). ABORT intent and terminalization each obtain fresh operation-scoped context. Recovery authorization now returns `(row, context)` rather than a boolean-authorized row. All lifecycle callers must keep the same stable upload lock across authorization and mutation; this candidate is not yet wired into active service composition.

Added/updated static tests for stale revocation epoch rejection before CHUNK cursor mutation, grant substitution rejection before state transition, immutable context, expiry, tuple mismatch, and callback contracts. GitHub readback confirms source/test content. Tests have NOT been executed; no pytest, CI, or runtime PASS is claimed.

Source commits: context model `517c08997a350e791990eb82566c375f824297fb`; ledger enforcement `b6a101de66ca3219169036f3793ac8116507bb59` plus completion check `71c9cdd054004807f9ecef06b7bf20f3b11deb90`; lifecycle bridge `41ec9dbe3307e33e3442922352ba91770cc0ee96` and fresh-per-mutation correction `cc607e90baf9c54880ea2d11303de5e4ca63db0e`; CHUNK `686c9e231ecc0b6186f578725aa82b0af9083bd7`, formatting correction `560856f5a1a7ba8c63b329603624f4e133bbae89`, current-row guard `119ebe0d8dcba88e547bdf156c6395edd2d1c52a`; expiry guard `bff99ddfd395a75fc7e8de281dccd101f2025a4f`.

Test commits: ledger context migration `41e824e0592e35221787c9843ac6033dae9aacfa`, revocation/grant regressions `e80d7a5136c5056420165bb9309765113f7f8249`; bridge contract `f9852d5a2513937e539672afc3db23283e98f444`; CHUNK contract `50611366e44e0d322e4d7b330fa88c0fae21ea98` and current-row assertion `87c39bffac4aaa7014773e686dcaa6768818efd9`; typed authority contract `0ee23fa25ad9f1f6d4d32bd693a0af6ad7951081`.

Readback hashes: authority model `385d1294c4fe4f294f9ffa9819e0b2c335d1da5e`; ledger `94e68da19ad27ffb8a671c19a018a228d5e1268c`; bridge `5f7fca102fea1294ca52c9a01ede91ad89eeb2d8`; CHUNK adapter `a0ac1eb637663ec05990f6efb2cfba0a45de9aa8`; ledger tests `39fded12cdf969b0bddcaa1dda0ca18b642625d4`; bridge tests `e3df7bf5199a9fbd9d8a6ba6eb553c7f272c8c15`; CHUNK tests `a7afa15534b23c981ccf540c80468a3f58560c09`; context tests `d38f6b6334a69c673146f690b46346876c78b232`.

Disposition: F02 remains CANDIDATE ONLY until the trusted Core producer and all lifecycle paths are composed and runtime-tested under the shared lock contract. F03/F04 remain BLOCKED; F01 remains BLOCKED; Execution Gate CLOSED; Release NOT APPROVED.

## 20. BEGIN authority closure and authorization-expiry correction — 2026-12-15

Follow-up full-lifecycle audit found that the previous §19 handoff had not yet required fresh Core context on the BEGIN ledger path. `reserve_begin_intent`, `record_begin_staging_identity`, `commit_begin_intent`, and `abort_begin_intent` now require an explicit context and compare the complete persisted authority tuple with the intent row inside the SQLite transaction before quota, staging identity, session, or terminal-state mutation. The BEGIN adapter now requires `authorize_begin` to return exactly `{grant_row, authority_context}`, validates the typed context against the grant row, and passes it through all BEGIN ledger writes. PREPARED-BEGIN recovery now requires a typed `recover_begin` context and validates it against the locked durable intent before filesystem inspection; the same context is passed to the atomic intent-abort/quota-release transaction.

Added static regression assertions for BEGIN/recovery handoff and ledger regressions for substituted revocation epoch and mapping version before reservation/staging mutation. Updated POSIX recovery tests and callback fixtures for the new context shape; tests remain authored/read-back only, NOT EXECUTED.

A second design correction separates the persisted grant/session `expires_at` from the short-lived `authority_expires_at` on each fresh Core response. This is necessary because an expired upload grant may still be eligible for a separately authorized recovery operation; conflating grant expiry with the authorization response TTL would make recovery impossible. The context's `as_dict()` returns only the persisted tuple for exact ledger comparison; `from_core_result()` independently rejects expired authorization-response TTL. The Core producer must still enforce operation-specific grant/recovery policy.

Additional source commits: BEGIN ledger enforcement `098393f5faa74eadedf35b2b69aca16c09ad2132`; BEGIN adapter `69419d64521b51b5fea369428629f468690149b4`, line-break correction `c5e5ea194b11e56fbc3ea8f48cd0a0d3ea59b1a3`; PREPARED recovery `41527ca3d522f0a73946be7c29190ed0efcdf491`; authority TTL separation `9d32d86d0f87b610224045efed13a1a2d310188f`.

Additional test commits: ledger BEGIN tests `22dd949dcd62f138a82789046e5b5936850a1be6`, `5f30346f9bd52569eef063ea31b7498e3b021522`, and context fixture `3cf35f8f8ba46b9cdd32a09eaf34ad5e70ad8ec8`; BEGIN static contract `eb8b5bc476d4811d6ad6d44d2944620cde4de5a0`; POSIX recovery fixture `9bfc636e249fa9812879d729b408f8e501519c3e` and authority TTL fixture `018394e95628467295f8bda14c66b3a8d8347ea2`; typed context tests `9c71eee69ec3d924ed9a02a42bcfd35f5e2b88b0`.

Readback hashes: authority contract `a01b141811b91b1342213cacd87bb2d554df332c`; BEGIN adapter `12e011c30520fbb29ee923e4ead8de15c7708711`; recovery adapter `5912921b470892dd0264222129659f060f4059a4`; ledger `5c5dc1966609e1f5f59d88f81e8f8ccc9789fd2e`; ledger tests `139cbba4490d81936388149ae3c35e2d95ee67c9`; POSIX recovery tests `7d2bd827ac949ce792014637ae206a18895c563c`; typed context tests `ecd28a1ed82a2e76249dbc5436591d6e61fe784f`.

Disposition: the source-level ledger and handler contracts now require fresh typed Core contexts across BEGIN, CHUNK, FINALIZE, ABORT and the inspected recovery paths. This does NOT prove the Core producer is mounted, authenticated, policy-backed, or wired into active service composition; filesystem mutations and DB transactions are not demonstrated under one runtime lock by tests yet. F02 remains CANDIDATE pending service composition and runtime/fault-injection tests. F03/F04/F01 remain BLOCKED; Execution Gate CLOSED; Release NOT RELEASED.

## 21. ABORT/FINALIZE recovery propagation and legacy-candidate quarantine — 2026-12-15

Integration readback found the lifecycle bridge API change also required updating its consumers: `recovery_authorization_v2` now returns `(row, context)`, and V3 ABORT/FINALIZE recovery had still expected a row-only return and called ledger publication/terminal methods without context. Updated the V3 recovery handler to unpack the pair, retain fresh authorization before filesystem inspection, reauthorize immediately before every publication-identity and completion ledger mutation, and pass context into those writes. ABORT intent and terminal transitions now call the bridge with the operation-specific Core authorizer. FINALIZE recovery compares immutable upload/authority/publication binding fields while allowing the expected `final_device/final_inode` update between identity-record and terminal completion; exact full-row equality would incorrectly reject the normal crash-recovery retry after identity persistence.

Updated static ABORT/FINALIZE contracts and full POSIX lifecycle test composition to return typed contexts for BEGIN/CHUNK/ABORT and pass contexts into ledger mutation callbacks. These are source/test updates only; tests have NOT been executed.

Marked three older candidate modules explicitly SUPERSEDED and NOT COMPATIBLE with the current authority-required Ledger V2 API: `sandbox_upload_handle_begin_v2_intent_first_candidate.py`, `sandbox_upload_handle_begin_intent_recovery_v3_candidate.py`, and `sandbox_upload_handle_abort_recovery_v2_store_candidate.py`. They must not be selected as active handlers; current candidates are BEGIN v3 + recovery v4 and ABORT/FINALIZE recovery v3.

Further source commits: ledger mutation-boundary revalidation `4d21df2333c848a20317dbe602d98567a493ee38`, import correction `c6b5a7819e674120145f4192cb1b6d42040f5ee8`; ABORT/FINALIZE recovery propagation `2797e58713ddd5822230285c534402fbaa340dc0`, finalization retry-binding correction `cb6eb30d57367884aae140502d629218130c761c`; superseded-candidate notices `818a510944cfda678adb4a15130daf6fd0bd103e`, `474cceb322c776304230f098635d73f1c163e616`, `8bc949b587eaa76ad7b76f664aaa069adc2ee6f8`.

Further test commits: full POSIX lifecycle context composition `493589ea99f595ec915b68f8a1fb5642fde3f78c`; ABORT contract `c157b962ac9d180ea4d2bb45f97859c2707cd0b3` and assertion correction `c4969e4edeb905a162d3944f38e509d7929acf38`; FINALIZE recovery contract `c165248961e485cf2d3f9b0054ab0abe4afdd39a`; ledger context fixtures `880e01c859c4aecf5b96b0d5a58669b5c7905997`; POSIX BEGIN fixture corrections `79ccef3ed6128df1a85ee68e8fba7790c470c266`.

Readback hashes: Ledger V2 `928a208fb871626ffcd4a16b45a7397bcf566073`; ABORT/FINALIZE recovery V3 `046e31ea3d1d66a1ff1b04f102072f45f8fa556d`; full POSIX lifecycle tests `cf359c5d3e8d88e7b2cf82bd2df748e3dc521264`; ABORT contract `35cb2241be76b09cdd788c477337884ebd615753`; FINALIZE contract `d948be5674c2014a6c1a4db776e54596442db9a9`; ledger tests `447854b1f2c2fd92849e56c024b58be0cbcc0166`.

Disposition remains: source-level candidate paths now propagate typed contexts across inspected BEGIN, CHUNK, FINALIZE, ABORT and recovery writes. No pytest/CI/runtime was executed. Trusted Core producer, authenticated principal derivation, active service composition, stable lock/root provisioning and Windows backend remain unproven. F02 CANDIDATE ONLY; F01/F03/F04 BLOCKED; Execution Gate CLOSED; Release NOT RELEASED.


## 22. V4 audit-schema reopen validation — 2026-12-15

Further review of `initialize_schema()` found that the existing V4 path validated only the legacy/base audit columns. A database marked user_version=4 but missing one or more authority provenance columns could therefore pass the preflight column check. Added a version-4-specific required-column check for grant_id, session_id, mapping_id/version, policy_version, revocation_epoch and expires_at; incompatible V4 databases now fail closed on reopen. Added a static source-contract test for V4 reopen validation and the V3→V4 migration ordering. This is not an executed SQLite migration test.

Source commit: `3e09a40edc1b8f7f9efa39dcba32fd8a5416ec50`. Static test commit: `24981295dceba421047f950e4bc6debeef43f82b`.

Disposition unchanged: F02 candidate only; schema test authored/readback only, not executed. F01/F03/F04 blocked; Execution Gate CLOSED; Release NOT RELEASED.


## 23. F03 FINALIZE permit-store reopen and clock validation — 2026-12-15

Continued the bounded F03 persistence audit without inventing a Core route. The isolated `SQLiteFinalizePermitStoreV1` already uses `BEGIN IMMEDIATE`, conditional ISSUED→CONSUMED, token-digest comparison, expiry check, uniqueness on grant/upload and append-only audit triggers. Its reopen path previously checked only table names and schema version, not required columns or audit immutability triggers. It now validates the complete required column set for both tables and requires both append-only audit triggers on every reopen; malformed or tampered V1 databases fail closed. Added regression tests for incomplete V1 tables and missing triggers. Also added strict validation for injected `now` values so bool/float/negative/non-integer clock values cannot alter permit expiry semantics; tests cover bool and float.

Source commits: schema validation `e0abbeb4698f7b7044648f14807394741ee5576b`; clock validation `baef4c90c6f8cd57342cda2cfdf40a10bbf3d25f`. Test commits: malformed schema/trigger tests `9dfa0203f2d6e070801f3437234d8e0201e87155`; clock tests `bc58366c50ece5f2b9052fd050f134912452a272`.

Readback blob hashes: permit store `72d04c696f226821c7ca69689f819fc4b92bf2b8`; permit tests `13736fb100e7e33f9021ab082e2e082d6a9541bb`.

This does not supply Core authentication, grant issuance, policy/revocation revalidation, cross-store atomicity, a :8000 route or MCP :8030 registration. F03 remains BLOCKED; tests authored/read back only, NOT EXECUTED. F01/F04 remain BLOCKED; F02 remains CANDIDATE; Execution Gate CLOSED; Release NOT RELEASED.


## 24. FINALIZE recovery exact recorded-identity revalidation — 2026-12-15

A final recovery-path audit tightened the binding check between the first authorization read and subsequent ledger writes. The FINALIZING recovery helper now checks the immutable grant/Work/mapping/policy/destination/staging binding and also verifies the exact `final_device/final_inode` pair. Before identity persistence, the pair must remain equal to the pre-mutation snapshot; before terminal completion, it must equal the exact filesystem identity just verified and published. This permits the expected first identity-record transition while rejecting a changed or substituted recorded destination identity. Added a static regression assertion. Not executed.

Source commit: `9847e4b42eb30d86b47fd493484aac8a48834c40`; static test commits: `b2f12e111b577ddc0a23e8f09f1177f51af3de6e`, correction `bbc1df58aaa41035471d6cd493ca431a66bb2633`.

Readback blob hashes: recovery handler `809cd1cf5825445c6f64ccc0e8a3b03a2c819049`; FINALIZE recovery test `60dc016856a06cad77162d7dea51cb237b839535`.

Disposition remains candidate-only; no runtime/pytest/CI proof. F01/F03/F04 blocked; F02 candidate; Execution Gate CLOSED; Release NOT RELEASED.


## 25. Co continuation review handoff — draft PR #122 — 2026-12-15

Opened draft PR [#122](https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/122) from `co/w28-completion-integration-20261215` into `work/28-mcp-tooling-platform` so the complete 68-file W28 delta is visible for independent review. At creation, GitHub reported `draft=true`, `merged=false`, `mergeable=false`, head SHA `56d7944c986286724971bad5d5800dd313a8098e`, base SHA `a07ceae5f702faf20ca7deefb91b2b5477c7a7f7`. Do not interpret opening the PR as approval, mergeability or test success. The PR body explicitly records no pytest/CI/runtime execution, no trusted Core context producer, no canonical Core :8000 upload route, no cross-store transaction and no active :8030 upload registration. PR #108 remains a separate older draft on a different head and was not changed.

Disposition unchanged: F01 BLOCKED; F02 CANDIDATE ONLY; F03 BLOCKED; F04 BLOCKED; Execution Gate CLOSED; Release NOT RELEASED.


## 26. Exact-head workflow status readback — 2026-12-15

After the documentation/register commits, PR #122 metadata refresh reports `draft=true`, `merged=false`, `mergeable=true`, head SHA `31fb0724200157979f6b9bf39aa4d897fd9406bf`, base SHA `a07ceae5f702faf20ca7deefb91b2b5477c7a7f7`. The earlier `mergeable=false` value was the immediate creation snapshot; it changed on refresh and is not the current metadata. Queried workflow runs for the exact current head with event `push`: zero runs were returned. Therefore there is no CI result for this SHA. No workflow was dispatched and no tests were executed.


## 27. Final continuation HEAD readback — 2026-12-15

After §26 and register updates, final branch/PR readback is head `29e48090b37c471c0ac89e59bfc335921c7b374b`; PR #122 remains draft, unmerged, `mergeable=true`, base `a07ceae5f702faf20ca7deefb91b2b5477c7a7f7`. A second exact-head `push` workflow lookup for this final SHA also returned zero runs. This is the final SHA for this continuation turn; it has no CI or test result.


## 28. FINALIZE permit schema semantic-integrity checks — 2026-12-15

A deeper reopen audit found that checking required column names and the presence of trigger names was insufficient: a tampered database could retain all columns and trigger names while dropping the `UNIQUE(grant_id, upload_id)` constraint or replacing an append-only trigger body with a no-op. Reopen validation now inspects unique-index column semantics and verifies that both named audit triggers are `BEFORE UPDATE/DELETE` triggers whose bodies invoke `RAISE(ABORT, ...)`. Added regression tests for a structurally complete table missing grant/upload uniqueness and a same-name non-immutable trigger. This remains source/test authoring and GitHub readback only; no pytest or SQLite runtime execution.

Source commit: `b62dece39d2177d752fa4ad71dc9be80a833f8c5`. Test commit: `3ce2147970c14cb11ab8cbb6afb65c48596567f9`.

This hardens the standalone permit persistence primitive only. It does not implement Core authentication, upload capability issuance, policy/revocation revalidation, cross-store recovery, Core :8000 mounting or MCP :8030 registration. F03 remains BLOCKED; Execution Gate CLOSED; Release NOT RELEASED.


## 29. F04 quarantine-boundary regression guard — 2026-12-15

The source audit confirms that the existing unified registry/factory and `mcp_tool_registration_v1.py` are legacy MCP :8020 registration surfaces, not the connected Build MCP :8030 provider seam. Added a static, side-effect-free regression guard asserting that the four upload operation names do not appear in the quarantined :8020 unified registry or the existing generic registration helper. This prevents a future patch from treating the legacy :8020 server as the upload deployment target. It does not discover or register any tool on :8030 and is not evidence of live tools/list parity.

Test commit: `31b41a856fdb4eb02446ee982397e6608305a03c`. GitHub source readback only; test NOT EXECUTED.

F04 remains BLOCKED pending canonical :8030 source/entrypoint, authenticated provider injection and live process identity/tools-list verification. F01/F03 remain BLOCKED; F02 CANDIDATE ONLY; Execution Gate CLOSED; Release NOT RELEASED.


## 30. Reconciliation against controlling DEC-15 R22, R4 addendum, R42 and F04 R23 — 2026-12-15

A later read-only Sandbox reconciliation located controlling Work 28 evidence not present in the inspected GitHub continuation tree:
- `06_EVIDENCE/XU_W28_DEC15_FINAL_ACCEPTANCE_AND_RELEASE_READINESS_MATRIX_R22_20261215.md`: DEC-15 NOT READY; Execution Gate CLOSED; Release NOT AUTHORIZED. F01 BLOCKED; F02 PARTIAL/NOT VERIFIED; F03/F04 BLOCKED; G13 NOT VERIFIED; G14 PARTIAL; G15 NOT RUN; G16 CLOSED.
- `06_EVIDENCE/XU_W28_DECISION_REVIEW_OPERATOR_ACTIONABILITY_RECONCILIATION_R42_20261215.md`: Ka and An reviews have returned; R3 is NOT APPROVED; the existing R4 addendum reconciles findings only as a candidate, not a normative approved contract. No DDL or implementation is authorized before the R4 entry gate is satisfied. The immediate safe sequence is reconcile existing R4, freeze exact byte identities, then seek independent review on those exact bytes.
- `06_EVIDENCE/XU_W28_R6_R3_REVIEW_RECONCILIATION_AND_R4_ENTRY_GATE_20261214.md` already contains the R4 reconciliation addendum. Ka findings KA-R3-01..07 and An findings AN-R6-QA-01..08 are returned and mapped into candidate closure requirements. They must not be treated as approved or implemented.
- `06_EVIDENCE/XU_W28_DEC13_F04_EXISTING_CONTRACT_AND_8030_OPERATOR_EVIDENCE_PACK_R23_20261215.md`: F04 V1 contract exists as design-only; actual :8030 PID/source/registry/raw initialize/tools/list provenance remains blocked. It provides the authorized read-only operator collection checklist. No :8030 probe, restart or upload call is authorized from Sandbox.
- `06_EVIDENCE/XU_W28_RECOVERY_TAKEOVER_INFLIGHT_SIDE_EFFECT_PROTOCOL_AUDIT_R58_20261215.md`: recovery fence/lease alone cannot stop an already admitted OS syscall; F01 atomic mutation-admission serialization, durable in-flight operation lookup and quiescence barrier remain unproven. This is a critical F01 blocker not addressed by the isolated F02 context changes in this branch.

Exact-byte freeze check: Sandbox `sandbox_read_probe` reports original `size_bytes` while its returned UTF-8 text is newline-normalized. For the R4 entry-gate file, reported size is 20,302 bytes while re-encoding returned text is 20,238 bytes, and the 64-byte delta does not equal its 191 newline count, indicating mixed newline representation. Therefore an exact original-byte SHA-256 cannot be established from this readback surface. Do not publish the normalized-text digest as the original artifact hash. Ka/An readback size deltas equal their newline counts, but no independent raw-byte hash source was established in this pass. Exact-byte freeze remains OPEN pending raw-byte access from an authorized source/collector.

Governance correction: this Co branch and PR #122 were created before this controlling Sandbox readback. They are non-authoritative exploratory artifacts, not the canonical acceptance candidate. Updated PR #122 body to state MUST NOT MERGE / MUST NOT ACTIVATE and to preserve separation from PR #108. No source/test edits were made after this reconciliation. Do not treat branch hardening work in §§21–29 as approved R4 implementation or as gate closure.

Current disposition per controlling R22/R42/R23/R58: F01 BLOCKED; F02 PARTIAL / NOT VERIFIED; F03/F04 BLOCKED; G13 NOT VERIFIED; G14 PARTIAL; G15 NOT RUN; G16 CLOSED / NOT AUTHORIZED; Execution Gate CLOSED; runtime activation NOT AUTHORIZED; Release NOT RELEASED.
