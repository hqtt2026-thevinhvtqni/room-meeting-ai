# WP-CO-05 R-04 — B2b.5X Native Broker Integration Readiness Audit

Date: 2026-12-10
Task: 4
Status: SOURCE AUDIT COMPLETE / NATIVE BROKER IMPLEMENTATION BLOCKED
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Scope

Read-only audit after B2b.5T–W source/test work. Determine whether the typed IPC-to-journal adapter is connected to a real Windows Broker, whether Core Authority and OS identity inputs are available, and what remains before a native request can create an execution lease.

## 2. Positive evidence

The branch now contains:
- `execution_host/r04_broker_ipc_contract.py`: deterministic, non-authoritative protocol and lifecycle model;
- `execution_host/r04_canonical_request_digest.py`: canonical durable-binding and request-digest derivation;
- `execution_host/r04_durable_lease_journal.py`: SQLite event journal and atomic request receipts;
- `execution_host/r04_broker_journal_adapter.py`: typed structural validation, receipt-bearing ACQUIRE and lifecycle commit, and read-only lost-response reconciliation;
- corresponding tests wired into `.github/workflows/w14-r04-http-gate.yml`.

Hosted CI #369 / run `48520151841` verified the typed adapter and lost-response reconciliation on Ubuntu and hosted Windows. Hosted CI #371 / run `48520421587` verified additional FINALIZE_BEGIN / FINALIZE_COMMIT / REVOKE transition coverage on both hosted operating systems.

## 3. Negative integration evidence

The branch does not contain the candidate native Broker transport modules:
- `execution_host/windows_broker.py`: NOT FOUND;
- `execution_host/r04_windows_broker.py`: NOT FOUND;
- `execution_host/windows_named_pipe_broker.py`: NOT FOUND;
- `execution_host/r04_named_pipe_server.py`: NOT FOUND;
- `execution_host/broker.py`: NOT FOUND.

The existing `execution_host/host.py` is a general ExecutionHost implementation. Its imports and public methods do not import or invoke the new R-04 typed adapter, do not create a Windows Named Pipe, and do not establish a dedicated service boundary. The adapter currently appears as a source/test primitive, not as a production call path.

The current machine-policy parser returns `MachinePolicyShape`, explicitly non-authoritative. The bootstrap contract returns `COMPLETE_FOR_REVIEW_NOT_AUTHORITY` even when all synthetic observations are AVAILABLE. The authenticated owner-policy design is marked DESIGN ONLY and states no trust provider or owner enforcement is implemented.

The Windows Broker implementation contract explicitly says BROKER NOT IMPLEMENTED and requires a separately provisioned service identity, authenticated Named Pipe, trusted peer identity, protected snapshot namespace, restricted worker token, Job Object and signed attestation.

## 4. Decision — do not fabricate the missing trust providers

Do not add a Python-only Named Pipe facade and label it authenticated. Do not treat `PeerBinding`, `ProcessIdentity`, `MachinePolicyShape`, a fingerprint, a caller-supplied SID, or a Python dataclass as an OS-authenticated capability.

A valid production path requires all of the following inputs before the typed adapter is called:
1. Server-side pipe client PID from the actual pipe handle.
2. Opened process handle with independently verified process creation identity and image/file identity.
3. Impersonated client token with verified SID, session, integrity and required group/privilege facts.
4. Broker service process identity and service SID obtained from the running service token.
5. Core-authoritative Grant, Work, Execution, policy revision and source digest.
6. Authenticated machine policy bytes, independent trust anchor, signature/revocation/trusted-time verification and protected anti-rollback state.
7. Handle-pinned Snapshot, Workspace root and Job Object identities.
8. A service/process boundary ensuring untrusted W14/Worker code cannot call raw journal APIs or manipulate Broker-owned handles.

No local SID, trust anchor, service identity, key, ACL profile or protected path is selected by this audit.

## 5. Safe next implementation order

B2b.6A — Freeze the native Broker service/IPC composition contract and its exact OS API evidence requirements.
B2b.6B — Implement a native peer-authentication provider only after service identity and provisioning profile are selected.
B2b.6C — Implement authenticated machine-policy bootstrap and owner-rule resolution; syntax parser remains non-authoritative.
B2b.6D — Compose the trusted provider outputs into a Broker-only adapter entrypoint; keep raw journal methods inaccessible to request handlers by module/process composition.
B2b.6E — Add native ACL/handle-relative snapshot and Job Object lifecycle providers.
B2b.6F — Add signed attestation, independent verifier and release verifier.
B2b.6G — Wire W14 and W10 only after native provider tests and fail-closed evidence exist.

The order must not be collapsed. In particular, typed request digest and SQLite receipt correctness do not imply authentication, authorization, filesystem isolation, process containment or release safety.

## 6. Gate status

- B2b.5T canonical binding/request digest: SOURCE + HOSTED CI VERIFIED.
- B2b.5U typed Broker-to-journal adapter: SOURCE + HOSTED CI VERIFIED.
- B2b.5V typed lost-response reconciliation: SOURCE + HOSTED CI VERIFIED.
- B2b.5W bounded IPC shape validation: SOURCE ADDED; CI #376 pending at audit time.
- Native Named Pipe Broker: NOT IMPLEMENTED.
- Core Authority integration: NOT IMPLEMENTED / NOT VERIFIED.
- Authenticated machine-policy provider / owner enforcement: NOT IMPLEMENTED.
- Native ACL, restricted token, Job Object launch and signed attestation: NOT IMPLEMENTED.
- Windows 10 build 19045 LocalSystem acceptance: NOT RUN.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.

[KÝ: XU | COORDINATOR]
