# WP-CO-05 R-04 — IPC / Durable Lease Journal Cross-Component Reconciliation Audit (B2b.5O)

Date: 2026-12-10  
Status: READ-ONLY SOURCE/DESIGN AUDIT COMPLETE / INTEGRATION NOT IMPLEMENTED  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Reviewed source: `execution_host/r04_broker_ipc_contract.py`, `execution_host/r04_durable_lease_journal.py`

## 1. Purpose

Reconcile the B2b.5M non-authoritative IPC lifecycle model with the B2b.5N non-authoritative SQLite lease journal. This audit identifies which transitions align, which boundaries are intentionally different, and what an eventual Broker adapter must prove. It does not connect the two modules or grant execution authority.

## 2. State mapping

| IPC contract | Durable journal | Disposition |
|---|---|---|
| NEW → ACTIVE via ACQUIRE | `create()` writes `ACQUIRE_COMMITTED`, sequence 1, generation 1, state ACTIVE | Aligned if durable create is the atomic ACQUIRE commit |
| ACTIVE → ACTIVE via USE | `USE_COMMITTED` | Aligned |
| ACTIVE → FINALIZING | `FINALIZE_STARTED` | Aligned |
| FINALIZING → FINALIZED | `FINALIZE_COMMITTED` | Aligned |
| ACTIVE/FINALIZED → REVOKING | `REVOKE_STARTED` | Aligned |
| REVOKING → RELEASED | No journal transition exists | Intentional safety boundary; IPC model's RELEASE is not a durable release decision |
| Nonterminal → UNKNOWN | `recover_after_restart()` writes `RECOVERY_FENCE`, increments generation and sets UNKNOWN | Aligned at reference-state level |
| UNKNOWN | No normal IPC operation accepted; journal excludes UNKNOWN from refencing after validating its chain | Aligned fail-closed terminal fence |

The SQLite journal intentionally has no `RELEASE_COMMITTED` transition and no API that changes UNKNOWN to RELEASED. The IPC model's four release booleans are test inputs only. They must never be wired directly to a production journal transition. A future release path needs a separate Broker-owned verifier that independently proves evidence sealing, writer-handle closure, Job termination and durable evidence finalization.

## 3. Sequence reconciliation

- IPC starts at `last_sequence=0`; ACQUIRE request uses sequence 1.
- Journal `create()` commits ACQUIRE as event sequence 1.
- For a subsequent IPC request with sequence `n`, the adapter would compare it to durable head sequence `n-1` and append event sequence `n`.
- The current modules do not implement this adapter or an idempotent result lookup for a request whose durable commit succeeded but whose response was lost.

Required future behavior: the journal event payload must retain request ID, request nonce, operation and a canonical request/binding digest. On retry, the Broker must inspect the exact committed event and return the prior result only if the request ID, nonce, operation, sequence and binding all match. It must never dispatch the worker a second time. A sequence conflict alone is not enough to distinguish a legitimate retry from a different request.

## 4. Generation and restart fencing

- Journal create begins at generation 1.
- Restart recovery increments generation and moves every nonterminal lease to UNKNOWN.
- IPC request now carries a positive lease generation and requires exact equality with the binding.
- A future adapter must source the expected generation from the validated durable head, not from W14 input.
- UNKNOWN remains non-resumable. A new execution must use a newly authorized lease identity/generation; it cannot reuse a stale request from the prior generation.
- The Broker process identity and W14 process identity are process/session bindings. A Broker restart changes process creation identity and must not silently resume the old lease.

The current code has no native process/Job inspection and no integration to enforce these rules.

## 5. Binding fingerprint boundary

The SQLite genesis event stores an opaque nonempty `binding_fingerprint`, while the IPC schema now carries the durable execution tuple:
- machine enrollment ID;
- lease ID and generation;
- Grant ID, Execution ID and policy epoch;
- snapshot ID;
- Workspace root ID;
- stable Job identity.

The journal does not currently compute or verify that fingerprint against those fields. Before integration, define one canonical serialization and exact digest encoding for this durable tuple, and require the Broker to derive it from trusted sources. The fingerprint is a consistency binding only; an unkeyed hash is not authenticity, signer identity or anti-rollback protection.

Channel nonce and process identities are per-channel/process bindings. They must be authenticated by the native IPC endpoint. They should not be confused with the durable immutable lease tuple or used as a substitute for machine enrollment and Core Grant validation.

## 6. Replay and crash behavior

- IPC tracks nonce and request ID in the in-memory Lease model.
- That replay cache is not durable and is lost on process restart.
- The journal persists event sequence and generation, but current event payloads do not yet carry the IPC request ID/nonce contract.
- Recovery fences nonterminal leases to UNKNOWN and increments generation. This prevents old-generation requests from being accepted if the eventual adapter enforces the binding.
- The current modules do not provide exactly-once request-result reconciliation across a lost response, crash or restart.

No exactly-once external side effect is claimed. Future adapter design must distinguish: request not committed; request committed but response lost; worker dispatched; worker outcome uncertain; Job terminated; evidence finalized; release proven. Any uncertainty after dispatch remains IN_DOUBT/UNKNOWN and must not auto-redispatch.

## 7. Required integration gates

Before any production Broker integration:
1. Trusted machine enrollment and Core Grant verification.
2. Canonical durable binding serialization/digest, with trusted inputs and protected anti-rollback epoch.
3. Authenticated Named Pipe peer identity, including process creation identity and token SID/session/integrity/privilege facts.
4. Broker-only native HANDLE ownership; no numeric HANDLE export to W14/Worker.
5. Durable request ID/nonce/event binding and idempotent commit-result lookup.
6. Lease generation sourced from validated journal head; restart fencing and stale-generation rejection.
7. Native snapshot/root handle pinning, ACL/effective-right verification and Job Object assignment/termination evidence.
8. Evidence finalization, independent read-only verification and release verifier.
9. Win10 build 19045 LocalSystem acceptance, crash/power-loss injection and recovery tests.
10. W14/W10 integration test proving the hard gate remains fail-closed until all above are satisfied.

## 8. Decision

B2b.5M and B2b.5N are compatible reference models through REVOKING and UNKNOWN, but they are not integrated. The missing durable RELEASE path is intentional and must remain closed until an independent native proof verifier exists. No code path may interpret the IPC model's caller-supplied release booleans as real OS evidence.

## 9. Gate status

- Cross-component source/design audit: COMPLETE.
- IPC contract: PURE / NON-AUTHORITATIVE.
- SQLite lease journal: REFERENCE / NON-AUTHORITATIVE.
- Adapter, durable replay reconciliation and release verifier: NOT IMPLEMENTED.
- Native IPC/Windows 10 build 19045 acceptance: NOT RUN.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.
