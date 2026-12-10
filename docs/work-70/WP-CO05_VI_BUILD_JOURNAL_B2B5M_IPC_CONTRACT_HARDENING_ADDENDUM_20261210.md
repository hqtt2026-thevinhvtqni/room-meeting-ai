# WP-CO-05 / R-04 — B2b.5M Broker IPC Contract Hardening Addendum

- Owner: Xu coordination
- Workstream: WP-CO-05, R-04, Task 4 — Broker IPC Contract & Capability Lifecycle
- Date-Time: 2026-12-10
- Status: SOURCE + TEST HARDENING IMPLEMENTED; CI #284–#290 SUCCESS; NO NATIVE IPC

## Finding F-06

Source review of the non-authoritative IPC/lifecycle model found:
1. Process PID, process creation time, session ID, request sequence and policy epoch used numeric comparisons without exact type validation; Python bool values could pass as integers.
2. Replay detection tracked nonce only. A repeated request ID paired with a fresh nonce and next sequence was not rejected.
3. Resource ID and release predicate inputs relied on truthiness rather than strict shape/type.
4. RECOVER could be applied to an already UNKNOWN lease, advancing the model sequence without adding authority or information.
5. Operation allowlist shape was not validated before constructing a set.

## Remediation

- ProcessIdentity numeric fields require exact integer types; PID and creation time positive, session ID nonnegative.
- PeerBinding policy epoch and Request sequence/policy epoch require exact positive integers.
- Process identity objects and resource ID shape are checked.
- Lease state and replay/resource collections are shape-checked.
- Lease tracks both seen nonces and seen request IDs; either replay is rejected.
- RELEASE predicate values must be actual booleans. This is still only a deterministic test input, never proof of native cleanup.
- RECOVER is restricted to nonterminal states other than UNKNOWN; an already UNKNOWN lease cannot be reprocessed through the normal request path.
- Operation allowlist requires a nonempty tuple of known enum values before duplicate detection.

## Regression coverage

Tests cover bool/float rejection for all numeric identity and request fields, request-ID replay with a new nonce, malformed resource ID, malformed Lease state, non-boolean release predicate, and repeated recovery on UNKNOWN.

## Commits and CI

- Initial B2b.5M source/test/workflow are recorded in the design document.
- IPC contract numeric and request replay guards: `78ccd70a9a8f8690cc6d0da65363167529354508`
- Identity object shape guards: `8783b9e0bf58f0969de3817205af1fd7b54dbb86`
- Numeric/request replay regression tests: `17711ed90535206f5fd4fe005fc295897585d3c7`
- Release/resource/state shape guards: `96033e8fe4f80fdc6758a1fe075caa2cde4f21d7`
- Additional shape tests: `3451cc413a9bbcc41ba9fe994b6d97e101d7733c`
- UNKNOWN recovery and allowlist refinement: `6a4ee0ef66e50c81a8f597e5325034ea8b61823c`
- UNKNOWN re-entry test: `aa10f70606e02c5ee69f510d66bb7a547abd7bab`
- Design reconciliation: `f3986a7da46b3b97ed874fdb1098239779cac625`

CI:
- #284 / `48488512463`: SUCCESS.
- #285 / `48488543610`: SUCCESS.
- #286 / `48488571585`: SUCCESS; Ubuntu 244 passed / 10 skipped; Windows 245 passed / 9 skipped.
- #287 / `48488629883`: SUCCESS; Ubuntu 244 passed / 10 skipped; Windows 245 passed / 9 skipped.
- #288 / `48488646795`: SUCCESS; Ubuntu 247 passed / 10 skipped; Windows 248 passed / 9 skipped.
- #289 / `48488738270`: SUCCESS; Ubuntu 247 passed / 10 skipped; Windows 248 passed / 9 skipped.
- #290 / `48488754887`: SUCCESS; Ubuntu 247 passed / 10 skipped; Windows 248 passed / 9 skipped.

## Limits

The contract is not an IPC implementation. ProcessIdentity and PeerBinding are caller-constructible claims. There is no Named Pipe, OS peer-token lookup, process creation-time query, image-file identity verification, nonce generator, MAC/signature, channel binding, trusted time, persistent replay cache, native HANDLE operation, Broker service, Job Object inspection, or production capability.

Release predicates remain caller-provided booleans in this model. Native implementation must derive them from independent Broker/OS-owned evidence. No Windows 10 build 19045 LocalSystem acceptance has run.

## Gate disposition

- B2b.5M pure contract: HARDENED / NON-AUTHORITATIVE.
- Native IPC and OS authentication: NOT IMPLEMENTED / NOT RUN.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.
