# WP-CO-05 R-04 — B2b.5T Canonical Binding and Request Digest Audit

Date: 2026-12-10
Task: 4
Status: TYPED ADAPTER EXISTS; RECONCILIATION BINDING FENCE HARDENED; CI #383 IN PROGRESS
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Finding

The B2b.5P pure model computes a canonical durable-binding fingerprint, but the SQLite journal's `create_request()` and `commit_request()` accept opaque fingerprint/digest strings from callers and validate only their `sha256:<64 lowercase hex>` shape. They do not recompute either value from the canonical binding and request payload.

The IPC `Request` contract already carries the request fields needed for deterministic digest derivation, including operation, sequence, request ID, nonce, Grant/Execution/policy, Machine/Lease/Generation, Snapshot/Workspace/Job, channel nonce, peer process identity and resource ID. No adapter currently derives a digest from this object and passes a verified result into the durable journal.

This is a trust-boundary gap. Correct hash syntax and a hash-chained receipt do not prove that the digest corresponds to the request or that the binding values came from trusted sources.

## 2. Source added

Added `execution_host/r04_canonical_request_digest.py`:

- `durable_binding_from_peer()` validates the IPC peer binding and derives the exact B2b.5P durable tuple. It intentionally excludes per-channel nonce and broker/W14 process identities from the durable fingerprint.
- `canonical_request_bytes()` validates an IPC `Request` and serializes every request field, including the nested peer process identity, using sorted keys, compact JSON separators and UTF-8.
- `canonical_request_digest()` computes lowercase SHA-256 with the `sha256:` prefix from those canonical bytes. The caller supplies the typed request object, not a digest string.

Source commit: `d45cf0a15c99a6d73cbbe62eb0de5f5ab93bdc47`.

## 3. Regression coverage added

Added `tests/test_w14_r04_canonical_request_digest.py`:

- stable canonical serialization and digest format;
- every request payload field changes the digest;
- every peer process-identity field changes the digest;
- malformed request object rejected before hashing;
- durable fingerprint excludes channel nonce and per-process identities;
- every durable binding field changes the durable fingerprint.

Test commit: `bccd25970f574029e2fe15713ae57b7ac5e9688e`.

## 4. Critical limitation — helper is not adapter integration

These helpers are deterministic derivation primitives only. They do not establish that:

- the peer PID/token/process creation identity was obtained from authenticated Named Pipe APIs rather than caller claims;
- Machine enrollment, Grant, policy epoch, Snapshot, Workspace root or Job identity came from trusted authority/OS state;
- the IPC request's binding equals the current validated durable lease head;
- the computed values are the only values accepted by SQLite;
- Broker ACQUIRE uses `create_request()` and later operations use `commit_request()`/ `reconcile_request()`.

The current journal API still accepts opaque caller-supplied fingerprint and request-digest strings. A follow-on adapter/API hardening step must accept typed canonical binding/request objects, recompute both digests inside the trusted Broker boundary, compare the complete binding to the lease head, and persist only those computed values. Until then, B2b.5T does not close the trust gap.

## 5. Decision and safety boundary

- Canonical serialization and digest derivation helpers: SOURCE ADDED.
- Unit regression suite: ADDED; CI status pending.
- SQLite API remains a low-level primitive accepting strings; typed adapter recomputes both values before invoking it.
- Typed Broker-to-journal adapter exists at `execution_host/r04_broker_journal_adapter.py`; focused tests exist at `tests/test_w14_r04_broker_journal_adapter.py`.
- Runtime call-site integration from the privileged Windows IPC server into this adapter: NOT VERIFIED.
- Native authenticated Named Pipe peer acquisition: NOT IMPLEMENTED.
- Hashes remain unkeyed consistency digests, not signatures, authentication or anti-rollback anchors.
- No worker dispatch, retry, authorization, RELEASE, automatic resume, service installation, privilege/ACL change, deployment or merge was performed.
- W14 HTTP 503 remains CLOSED; G1 CLOSED; Layer B BLOCKED; Layer C NOT RUN.
- Windows 10 build 19045 LocalSystem acceptance remains NOT RUN.
- PR #100 remains OPEN / DRAFT / UNMERGED.

[KÝ: XU | COORDINATOR]


## 6. Source re-read correction and B2b.5T adapter hardening

A subsequent full branch read found that the typed adapter and its focused test suite were already present. The earlier statement that no Broker/Journal adapter existed was stale and is corrected here. The existing adapter:
- validates the typed `PeerBinding` and `Request`;
- requires all durable binding fields plus channel nonce to match;
- requires request peer identity to equal the W14 identity in the binding;
- computes the durable fingerprint and request digest internally;
- routes ACQUIRE through `create_request()`, and USE / FINALIZE_BEGIN / FINALIZE_COMMIT / REVOKE through `commit_request()`;
- provides read-only lost-response reconciliation.

### Newly discovered reconciliation gap

Before hardening, `reconcile_validated_ipc_request()` compared the proposed request intent with receipts, but did not first compare the supplied binding fingerprint with the persisted genesis binding fingerprint. If the verified head was immediately before the request sequence and no receipt existed, a request under a different durable binding could be classified as `NOT_COMMITTED`. That classification would be unsafe because the request did not belong to the lease represented by the journal.

### Fixes added

- `SQLiteLeaseJournal.get_binding_fingerprint()` now verifies the full event/receipt chain before returning the genesis binding fingerprint.
- `reconcile_validated_ipc_request()` now requires that persisted fingerprint to equal the canonical fingerprint derived from the supplied binding. Mismatch or unverifiable chain fails closed as `BrokerAdapterError`, never `NOT_COMMITTED`.
- Added regressions for mismatched binding at the pre-request head and corrupted durable chain.
- Added both canonical-digest and broker-adapter test files to the R-04 CI pytest command.

Commits:
- verified genesis binding accessor: `b5ea68a9ac134dee07104709579da11021391ab9`
- reconciliation binding fence: `e8ebad225c9a5f07a5ef12db19ee2b961cc7390f`
- mismatch/corruption regressions: `006ad800eea6262206cd1a21ad8576aab1c61a34`
- CI workflow includes adapter suite: `75bd3f5b2e162305fde42d1bb9b4d871770903ad`

CI #383 / run `48522689757` is associated with the workflow update that includes both new test modules and the reconciliation binding-fence regressions. Both jobs completed SUCCESS:
- Ubuntu Python 3.12: 394 passed / 10 skipped.
- Windows hosted Python 3.12: 395 passed / 9 skipped.
- Windows PowerShell acceptance-script parse: SUCCESS.
- Synthetic JUnit gate cases: SUCCESS.
- Privileged runner fail-closed check: SUCCESS.

This is hosted Windows, not native Windows 10 build 19045 LocalSystem acceptance.

### Remaining trust boundary

The adapter remains a reference integration, not a running privileged Broker. It does not itself authenticate Named Pipe clients, query the Windows token/PID/process creation identity, resolve Core Authority, verify machine enrollment or policy, inspect Job Object handles, or authorize worker dispatch. The caller must supply values obtained from those trusted sources. No end-to-end W37 Core → W14 → W10 execution proof is claimed.
