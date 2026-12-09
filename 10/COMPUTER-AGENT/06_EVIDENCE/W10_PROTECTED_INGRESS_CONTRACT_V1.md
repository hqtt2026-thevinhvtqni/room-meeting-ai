# W10 Protected W14 Ingress Contract v1

Status: implementation candidate; not deployed or owner-PC verified.

## Trust boundary

- Endpoint: `POST /room-hop/execute`.
- Caller: W14 service only, authenticated by `X-ROOM-HOP-W14-CREDENTIAL`.
- W10 independently calls Core using the supplied bearer Grant token.
- W10 verifies the active Grant and reads the durable Claim from Core before dispatch.
- W10 requires exact equality for Work ID, Grant ID, operation, source digest, policy revision, execution ID, nonce, Claim reference and request digest.
- Caller-supplied commands and arguments are not accepted. Operation IDs resolve through the deployment-managed W10 registry to fixed `run_pytest` arguments only.
- The legacy `/agent/host/execute` remains local-operator-only and disabled by default. It is not an alias for this endpoint.

## Required W10 configuration

- `ROOM_HOP_CORE_AUTHORITY_URL`: Core URL; HTTPS required except loopback development.
- `COMPUTER_AGENT_W14_CREDENTIAL`: high-entropy W14-to-W10 service credential, minimum 32 characters. It must match W14's `ROOM_HOP_W10_PROVIDER_CREDENTIAL` and be distinct from the Core-enrolled W14 identity credential used to request Grants. Provision out-of-band; do not commit or log it.
- `COMPUTER_AGENT_W14_LEDGER_PATH`: absolute durable SQLite path. Use persistent local storage, not a temporary directory.
- `COMPUTER_AGENT_W14_OPERATION_REGISTRY`: JSON object mapping operation IDs to fixed pytest operations, for example:
  `{"w70.contract-tests.v1":{"operation":"run_pytest","arguments":{"paths":["tests/contract"],"cwd":"."}}}`.
- `COMPUTER_AGENT_HOST_ALLOWED_ROOTS`: configured filesystem roots that contain the Core-bound execution workspace.
- `COMPUTER_AGENT_ALLOW_LIMITED_PROCESS_GROUP`: POSIX limited fallback toggle; this does not claim cgroup-v2 assurance.

The Core-returned `execution_workspace` and `evidence_root` must be reachable on the W10 host at the same canonical paths. If not, the protected endpoint fails closed. No path is accepted from the caller. Before durable reservation or ProcessSupervisor dispatch, W10 resolves the registry `cwd` and every pytest path and requires the `cwd` to remain inside the Core-bound `execution_workspace` and every test path to remain inside that selected `cwd`. An omitted `cwd` defaults to the Core-bound workspace. The legacy `COMPUTER_AGENT_HOST_ALLOWED_ROOTS` setting is a secondary filesystem guard; it cannot widen the protected operation's Core-bound workspace. Configure it narrowly to include only the required workspace.

## Durable replay behavior

W10 uses SQLite `BEGIN IMMEDIATE` and `synchronous=FULL` to reserve the pair (Grant ID, execution ID) before starting ProcessSupervisor. A matching completed replay returns the stored result. A duplicate with different nonce/Claim/request digest is a conflict. A prior RUNNING or IN_DOUBT reservation is never automatically dispatched again.

This is at-most-once dispatch protection. It is not a proof of exactly-once external side effects. If the process dies after reservation and before a confirmed result, the record remains non-replayable and requires operator reconciliation.

## Remaining acceptance limits

- Hosted CI exercises a real local Core HTTP server → W14 HTTP bridge/provider → W10 protected ingress → ProcessSupervisor/pytest path on Ubuntu and Windows. This is not a deployed Core/W14/W10 service, a physical Windows 10 owner-PC runtime, TLS termination, production secret provisioning, or durable storage survivability across host restart/power loss.
- W10 independently recomputes the Core canonical workspace source digest before dispatch, in addition to W14's pre-Claim preflight. This remains a path-based preflight check, not handle-based TOCTOU protection.
- No deployment, PC changes, merge, or main-branch update is authorized by this candidate.
