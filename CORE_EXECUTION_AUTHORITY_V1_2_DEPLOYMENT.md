# Core Execution Authority V1.2 — Deployment & Configuration

## Scope and fail-closed behavior

The Core HTTP entrypoint is `python -m room_hop_mcp.core_http_main` (default
bind `127.0.0.1:8000`). It mounts the existing Meeting API and additive
Work execution-grant routes in the same Core process. Missing or invalid
authority configuration leaves the Meeting API available and execution
routes return `503 execution_authority_not_configured`.

Do not bind Core or Execution Host to a public interface. For a remote Host,
use a private network with TLS and firewall rules allowing only enrolled
service identities. Plain HTTP is accepted only for loopback development.

## Core environment

Required environment variables:

- `ROOM_HOP_EXECUTION_IDENTITIES_JSON`: JSON object mapping enrolled service
  identity IDs to SHA-256 digests of high-entropy credentials. Store only
  lowercase 64-character SHA-256 digests, never raw credentials.
- `ROOM_HOP_EXECUTION_WORKS_JSON`: JSON object mapping canonical Work IDs
  (`W<number>`) to Work policies. Each policy must include `work_name`,
  `allowed_identities`, `workspace_root`, `execution_workspace`,
  `evidence_root`, and `source_sha256`. For W14 execution, also declare
  `allowed_purposes: ["room_hop_execute"]` and an explicit
  `allowed_operations` list of operation IDs.
- `ROOM_HOP_EXECUTION_STORE_PATH`: absolute path to persistent durable
  storage. Core writes a SQLite execution-claim store with durable
  transactions and an append-only hash-chained authority journal. Do not use
  ephemeral storage.

The `source_sha256` value is generated from the exact immutable execution
workspace using `core.execution_source_digest.workspace_source_sha256`.
Core verifies it when issuing a Grant; W14 recomputes it immediately before
Claim and dispatch. This is a preflight content binding, not a handle-based
time-of-check/time-of-use (TOCTOU) guard; handle-based enforcement remains a
separate acceptance requirement. Do not use a Git commit SHA in this field:
it is the SHA-256 of the canonical workspace file manifest and contents.

Core HTTP runtime options:

- `ROOM_HOP_CORE_BIND` (default `127.0.0.1`)
- `ROOM_HOP_CORE_PORT` (default `8000`)
- `ROOM_HOP_MEETINGS_DIR` (optional)

## Service identity secret

Generate a high-entropy credential out-of-band. Store only its SHA-256 digest
in Core's `ROOM_HOP_EXECUTION_IDENTITIES_JSON`; inject the raw credential
only into the enrolled MCP service's secret store and send it in
`X-ROOM-HOP-SERVICE-CREDENTIAL` over TLS/private transport. Never commit it,
print it, include it in logs, or put it in evidence.

Grant tokens are returned once by grant issuance, held in memory by the
requesting service, sent as `Authorization: Bearer ...` to Core's
validate/Claim/Complete routes, and never persisted in clear text. The WEE
bridge passes the token to W14 only over loopback HTTP or HTTPS.

## Execution Host environment

Required:

- `ROOM_HOP_CORE_AUTHORITY_URL`: private Core base URL, e.g.
  `https://core.internal.example`. Remote HTTP is rejected; loopback HTTP is
  allowed only for local development.
- `ROOM_HOP_EXECUTION_HOST_BIND`: private interface address; defaults to
  `127.0.0.1`.
- `ROOM_HOP_EXECUTION_HOST_PORT`: defaults to `8031`.
- `ROOM_HOP_W14_OPERATION_REGISTRY`: trusted deployment-managed JSON object
  mapping operation IDs to fixed pytest argv arrays, e.g.
  `{"w70.contract-tests.v1":["python","-m","pytest","-q","tests/test_execution_host.py"]}`.
  Only `pytest` or `python -m pytest` command vectors are accepted.
  Arbitrary shell, Node, Git and caller-provided commands are rejected.
- `ROOM_HOP_W10_PROVIDER_URL`: private W10 protected-ingress URL. Remote URLs must use HTTPS; plain HTTP is accepted only for loopback development.
- `ROOM_HOP_W10_PROVIDER_CREDENTIAL`: high-entropy W14-to-W10 service credential (minimum 32 characters), provisioned out-of-band and never committed or logged.

The Host accepts only a Core Grant with purpose `room_hop_execute` and an
operation explicitly allowed by that Work policy and configured in the
trusted operation registry. W14 must also be configured with the protected
W10 provider URL and service credential; otherwise `/health` remains BLOCKED
and no local W14 subprocess fallback is enabled. The caller cannot submit a WorkContext, workspace
paths, command, arbitrary operation parameters, or set `authorized=true`.
W14 obtains canonical Work paths and policy/source bindings from Core after
online Grant validation. The operation timeout is the Grant's
`max_timeout_seconds`; callers cannot increase it.

WEE must pass a stable `execution_id` and unique `nonce`. Retries for the
same execution must reuse both values. W14 performs the following sequence:

1. Validate the bearer Grant online and confirm Work, purpose and operation.
2. Recompute the canonical workspace source digest and compare it to the Grant.
3. Atomically Claim the execution in Core before dispatch.
4. Dispatch only a new Claim using the fixed operation registry command.
5. Persist output/evidence references and submit Complete with the canonical
   result-manifest SHA-256.
6. On uncertain Claim/Complete responses, look up the existing Claim. Never
   redispatch an existing Claim automatically; unresolved outcomes are
   returned as `IN_DOUBT`.

W14 process launch uses a Windows Job Object with
`KILL_ON_JOB_CLOSE`; the initial process thread is resumed only after Job
Object assignment. POSIX uses a new process group and group cleanup. Git
commit/push mutation paths are disabled in this execution contract.

If Core URL or operation registry is missing/invalid, the Host health route
returns BLOCKED and execution fails closed.

## W10 protected ingress environment

W10 is a separate execution boundary and uses its own configuration names.
Provision these values on the W10 service; do not substitute the W14 registry
or credential variable names:

- `ROOM_HOP_CORE_AUTHORITY_URL`: same private Core authority URL used for
  Grant validation and Claim lookup; remote connections require HTTPS.
- `COMPUTER_AGENT_W14_CREDENTIAL`: high-entropy W14-to-W10 service
  credential of at least 32 characters. It must match W14's
  `ROOM_HOP_W10_PROVIDER_CREDENTIAL` and be distinct from the Core-enrolled
  W14 identity credential used to request Grants. Provision out-of-band;
  never commit or log it.
- `COMPUTER_AGENT_W14_LEDGER_PATH`: absolute path to the persistent SQLite
  replay ledger on durable W10 storage. Do not use an ephemeral directory.
- `COMPUTER_AGENT_W14_OPERATION_REGISTRY`: deployment-managed JSON mapping
  each allowed operation ID to a fixed W10 operation object. The accepted
  shape is `{"w70.contract-tests.v1":{"operation":"run_pytest","arguments":{"paths":["tests/test_contract.py"],"cwd":null}}}`.
  Only `run_pytest` is accepted; paths and optional cwd are fixed by the
  deployment and must resolve within the Core-bound execution workspace.
- The Core Grant's `execution_workspace` and `evidence_root` must be
  available at the same canonical paths on W10. W10 fails closed when these
  paths, its ledger, registry, Core URL or service credential are unavailable.

W10 independently validates the active Core Grant, recomputes the source
digest, verifies the durable Claim binding, and reserves the execution ID in
its SQLite ledger before ProcessSupervisor dispatch. Exact completed replays
return the stored result; changed bindings conflict; RUNNING/uncertain results
remain `IN_DOUBT` and are never automatically redispatched.

## Core routes

- `POST /works/{work_id}/execution-grants` — enrolled service credential;
  issues a Work/purpose/operation-scoped short-lived Grant and returns the
  token once.
- `GET /works/{work_id}/execution-grants/{grant_id}` — enrolled identity
  status query; returns active/expired/revoked.
- `GET /works/{work_id}/execution-grants/{grant_id}/validate` — bearer Grant
  validation; returns canonical Work binding only when active.
- `POST /works/{work_id}/execution-grants/{grant_id}/claims` — atomic,
  replay-safe Claim before dispatch.
- `GET /works/{work_id}/execution-grants/{grant_id}/claims/{execution_id}` —
  read-only Claim lookup, including after Grant expiry/revocation.
- `POST /works/{work_id}/execution-grants/{grant_id}/claims/{execution_id}/complete`
  — idempotent Complete for an already committed Claim; does not redispatch.
- `POST /works/{work_id}/execution-grants/{grant_id}/runs` — legacy append-only
  Run Record route; not a substitute for Claim/Complete.
- `POST /works/{work_id}/execution-grants/{grant_id}/revoke` — revoke active
  Grant; blocks new Claims but does not erase an already committed outcome.

## W14 route

- `POST /execute` — accepts only the Grant envelope: Work ID, Grant ID,
  bearer Grant token, stable execution ID, nonce, operation ID and empty
  params. Caller WorkContext and caller command payloads are rejected.
- `GET /health` — reports BLOCKED until Core URL and the trusted operation
  registry are configured.

## Operational gates still required

1. Configure and protect Core credential digests, Work policy, source hash,
   persistent store and W14 operation registry in the approved secret/config
   manager.
2. Deploy the Core entrypoint through the existing approved Core service
   manager; do not start a second Core process on an occupied port.
3. Deploy the W14 Host build and configure private Core reachability.
4. Configure W10 with a distinct W14 service credential, Core authority URL,
   and trusted operation registry; verify W10 checks Core Grant and Claim
   bindings before dispatch and durably rejects duplicate execution IDs.
5. Verify runtime build hash, source hash, network boundary, process identity
   and PID.
6. Run live positive and negative probes: missing/invalid Grant, wrong Work,
   wrong operation, expired/revoked Grant, source hash mismatch, invalid or
   replayed nonce, concurrent Claim, timeout above Grant, caller-supplied
   command/WorkContext, Core unavailable, Complete response loss and
   `IN_DOUBT` reconciliation.
7. Verify durable records survive Core restart and remote GitHub source/branch
   readback matches the exact executed source snapshot.

No production identity, Work policy, secret, storage path, deployment host,
or existing Core process is fabricated by this document.
