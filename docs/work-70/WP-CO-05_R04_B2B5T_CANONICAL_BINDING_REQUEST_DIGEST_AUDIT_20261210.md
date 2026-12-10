# WP-CO-05 R-04 — B2b.5T Canonical Binding and Request Digest Audit

Date: 2026-12-10
Task: 4
Status: SOURCE + TESTS ADDED; CI READBACK PENDING; BROKER/JOURNAL ADAPTER NOT IMPLEMENTED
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
- SQLite recomputation/enforcement: NOT IMPLEMENTED.
- W14 Broker adapter and call-site migration: NOT IMPLEMENTED / NOT VERIFIED.
- Native authenticated Named Pipe peer acquisition: NOT IMPLEMENTED.
- Hashes remain unkeyed consistency digests, not signatures, authentication or anti-rollback anchors.
- No worker dispatch, retry, authorization, RELEASE, automatic resume, service installation, privilege/ACL change, deployment or merge was performed.
- W14 HTTP 503 remains CLOSED; G1 CLOSED; Layer B BLOCKED; Layer C NOT RUN.
- Windows 10 build 19045 LocalSystem acceptance remains NOT RUN.
- PR #100 remains OPEN / DRAFT / UNMERGED.

[KÝ: XU | COORDINATOR]
