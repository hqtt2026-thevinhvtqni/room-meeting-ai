# WP-CO-05 / R-04 — B2b.5O Cross-Component Reconciliation Journal Addendum

- Owner: Xu coordination
- Workstream: WP-CO-05, R-04, Task 4 — IPC / Durable Lease Journal
- Date-Time: 2026-12-10
- Status: READ-ONLY SOURCE/DESIGN AUDIT COMPLETE; NO ADAPTER IMPLEMENTED

## Review scope

Compared the exact PR #100 source for:
- `execution_host/r04_broker_ipc_contract.py`
- `execution_host/r04_durable_lease_journal.py`
- B2b.5M Broker IPC capability lifecycle design.

## Findings

1. IPC and SQLite journal transitions align from ACQUIRE through REVOKING and UNKNOWN when durable create is the ACQUIRE commit and each IPC sequence maps to the next durable event sequence.
2. IPC RELEASE → RELEASED has no matching SQLite journal transition. This is an intentional safety boundary; no production code may translate caller-supplied release booleans into durable release.
3. IPC request IDs/nonces are tracked only in the in-memory pure Lease model. Journal event payloads do not yet implement durable request replay/result reconciliation.
4. Journal generation increments on restart and fences nonterminal leases to UNKNOWN. IPC now carries lease generation, but no adapter sources it from the validated durable head.
5. Journal genesis stores an opaque binding fingerprint. It does not compute/verify the full durable machine/lease/Grant/Execution/policy/snapshot/root/Job tuple.
6. Broker/W14 process identity and channel nonce are per-process/channel claims; no OS-derived peer authentication or native IPC exists.
7. The reference models do not implement exactly-once result reconciliation across a lost response, crash, worker dispatch or Job termination.

## Decision

B2b.5M and B2b.5N are compatible reference models through REVOKING and UNKNOWN, but are not integrated. Keep RELEASED unavailable in the durable journal until an independent native Broker verifier establishes evidence sealing, writer-handle closure, Job termination and durable evidence finalization. UNKNOWN remains non-resumable and must never auto-redispatch.

The canonical durable binding serialization, event request ID/nonce fields, idempotent committed-result lookup, generation source, native peer authentication and release proof path remain explicit future gates.

## Artifact

- Cross-component reconciliation audit: `docs/work-70/WP-CO-05_R04_IPC_DURABLE_JOURNAL_CROSS_COMPONENT_RECONCILIATION_AUDIT_20261210.md`
- Audit commit: `0d96bac9107bca3dce1067915adb745bdab8da17`

## Gate status

- B2b.5M pure contract: HARDENED / CI-VERIFIED.
- B2b.5N journal reference: HARDENED / CI-VERIFIED.
- Cross-component adapter: NOT IMPLEMENTED.
- Durable replay/result reconciliation: NOT IMPLEMENTED.
- Native release verifier: NOT IMPLEMENTED.
- Native Win10 19045 acceptance: NOT RUN.
- Layer B BLOCKED; Layer C NOT RUN; runner INERT; W14 HTTP 503 and G1 CLOSED.
- PR #100 remains OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, deployment, merge or gate change was made.
