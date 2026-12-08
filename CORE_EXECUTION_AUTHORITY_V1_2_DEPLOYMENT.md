# Core Execution Authority V1.2 — Deployment & Configuration

## Scope and fail-closed behavior

The Core HTTP entrypoint is `python -m room_hop_mcp.core_http_main` (default
bind `127.0.0.1:8000`). It mounts the existing Meeting API and additive
Work execution-grant routes in the same Core process. Missing or invalid
authority configuration leaves the Meeting API available and execution
routes return `503 execution_authority_not_configured`.

Do not bind Core or Execution Host to a public interface. For a remote Host,
use a private network with TLS and firewall rules allowing only the enrolled
service identities. Plain HTTP is accepted by the Core and W14 clients only
for loopback development. Redirects are rejected so service credentials and
grant tokens cannot be forwarded to another origin.

## Core environment

Required environment variables:

- `ROOM_HOP_EXECUTION_IDENTITIES_JSON`: JSON object mapping enrolled service
  identity IDs to SHA-256 digests of their high-entropy credentials. Example
  shape: `{"w14-execution-host":"<64-lowercase-hex-sha256>"}`. Do not place raw
  credentials here.
- `ROOM_HOP_EXECUTION_WORKS_JSON`: JSON object mapping canonical Work IDs
  (`W<number>`) to the Work policy. Each policy must include
  `work_name`, `allowed_identities`, `workspace_root`,
  `execution_workspace`, `evidence_root`, and `source_sha256`.
  For the current WEE bridge, `allowed_purposes` MUST explicitly include
  `room_hop_execute`; the Core class default `pytest_run` is not compatible
  with that bridge purpose.
- `ROOM_HOP_EXECUTION_STORE_PATH`: absolute path to a persistent directory
  on durable storage. Core writes an append-only, fsynced, hash-chained JSONL
  event journal and a lock file. Do not place it on ephemeral storage.

The `source_sha256` value must be generated from the exact execution workspace
using the same canonical manifest algorithm as W14
(`execution_host.source_digest.workspace_source_sha256`). Do not use a Git
commit SHA in this field; it is a SHA-256 of the canonical workspace file
manifest and contents. The grant pins both this digest and the policy revision
at issuance; run recording compares against the grant-pinned digest.

Core HTTP runtime options:

- `ROOM_HOP_CORE_BIND` (default `127.0.0.1`)
- `ROOM_HOP_CORE_PORT` (default `8000`)
- `ROOM_HOP_MEETINGS_DIR` (optional)

## Service identity secret

Generate a high-entropy credential out-of-band. Store only its SHA-256 digest
in Core's `ROOM_HOP_EXECUTION_IDENTITIES_JSON`; inject the raw credential
only into the enrolled WEE/W14 service secret store and send it in
`X-ROOM-HOP-SERVICE-CREDENTIAL` over TLS/private transport. Never commit it,
print it, include it in logs, or put it in evidence.

Grant tokens are returned once by grant issuance, held in memory by the
requesting service, sent as `Authorization: Bearer ...` to W14, and never
persisted in clear text.

## WEE / W14 environment

- `ROOM_HOP_CORE_URL`: private Core base URL, e.g.
  `https://core.internal.example`. Loopback HTTP is allowed only for local
  development. This is the variable consumed by the current WEE bridge and
  W14 grant verifier.
- `ROOM_HOP_CORE_SERVICE_CREDENTIAL`: raw high-entropy service credential
  injected only into the enrolled WEE/W14 service secret store.
- `ROOM_HOP_W14_CORE_IDENTITY`: Core identity expected in the issued grant;
  defaults in code to `w14-execution-host`.
- `EXECUTION_HOST_URL`: W14 endpoint, default
  `http://127.0.0.1:8031`. Remote use requires HTTPS.
- `ROOM_HOP_W14_TOKEN`: WEE-to-W14 bearer credential. It must not be
  committed, logged, or placed in evidence.
- `ROOM_HOP_W14_LEDGER_PATH`: required durable dispatch-ledger path.

Both Core and W14 credential-bearing HTTP clients reject non-loopback plain
HTTP, URL userinfo, malformed destinations, query/fragment components, and
redirects. This is transport hardening only; it does not establish runtime
identity or network perimeter by itself.

## Current W14 execution-contract limitation

The current W14 `ExecutionRequest` model carries a raw command tuple,
timeout, artifact list and optional test flag. Core grants also carry a list
of named `allowed_operations`. The current W14 HTTP handler does not yet
prove a one-to-one mapping from each submitted command to one granted
operation. Therefore this source candidate MUST NOT be treated as an
operation-scoped execution release. The immutable-workspace lease gate also
remains closed until a real Windows broker and process-lifetime lease are
integrated.

No claim is made that W14 can currently execute a production task safely.

## Routes

- `POST /works/{work_id}/execution-grants` — enrolled service credential;
  issues a Work/purpose-scoped short-lived grant and returns the token once.
- `GET /works/{work_id}/execution-grants/{grant_id}` — enrolled identity
  status query; returns active/expired/revoked.
- `GET /works/{work_id}/execution-grants/{grant_id}/validate` — bearer grant
  validation for W14; returns canonical Work binding only when active.
- `POST /works/{work_id}/execution-grants/{grant_id}/runs` — bearer grant
  revalidation followed by append-only run record.
- `POST /works/{work_id}/execution-grants/{grant_id}/revoke` — revoke active
  grant.

## Operational gates still required

1. Configure and protect the Core credential digest, Work policy, source hash,
   and persistent store in the real deployment secret/config manager.
2. Deploy this Core entrypoint through the existing approved Core service
   manager; do not start a second Core process on an occupied port.
3. Deploy the W14 candidate and configure private Core reachability.
4. Verify runtime build hash, source hash, network boundary and PID.
5. Define and enforce the operation-to-command contract before any execution
   release.
6. Build and verify the Windows immutable workspace broker, restricted token,
   protected namespace and Job Object lifetime lease.
7. Run live positive and negative probes: missing credential, invalid
   credential, wrong identity, wrong Work, wrong purpose, expired/revoked
   grant, source hash mismatch, timeout above grant, ungranted operation,
   Core unavailable, redirect attempt, run-record failure.
8. Verify durable records survive Core restart and remote GitHub source/branch
   readback matches the exact executed source snapshot.

No production identity, Work policy, secret, storage path, deployment host,
or existing Core process is fabricated by this document.
