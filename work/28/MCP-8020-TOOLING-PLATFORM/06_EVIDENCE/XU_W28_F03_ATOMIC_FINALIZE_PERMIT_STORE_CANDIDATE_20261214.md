# Work 28 F03 — Atomic FINALIZE Permit Store Candidate

Date: 2026-12-14
Branch: xu/w28-f02-integration-candidate-20261214
Classification: isolated implementation candidate / not Core-integrated / not runtime-approved

## Delivered candidate

- Module: `04_CODE/sandbox_upload_finalize_permit_store_v1.py`
- Tests: `05_TEST/test_sandbox_upload_finalize_permit_store_v1.py`
- Persistence: SQLite with `BEGIN IMMEDIATE`, foreign keys enabled, busy timeout, `synchronous=FULL`, WAL journal mode and schema version guard.
- Permit claims bind grant ID, principal, canonical Work, upload ID, exact destination, mapping ID/version, policy version, revocation epoch, byte count and SHA-256.
- Raw permit token is not persisted; only SHA-256 token digest is stored. Public return values and audit events do not expose token material.
- Consumption performs exact binding and token digest checks, expiry check, conditional `ISSUED → CONSUMED` update and append-only audit event in one transaction.
- Unique grant/upload binding prevents issuing a second permit for the same upload through this store.
- Audit table has database triggers rejecting UPDATE and DELETE.
- Candidate tests cover exact consume, replay rejection, wrong binding/token, expiry, duplicate grant/upload, token non-disclosure, schema-version refusal and two-process concurrent consumption with exactly one winner.

## Security and integration boundaries

This module is only an atomic permit persistence primitive. It does not:
- authenticate or enroll a principal;
- issue or revoke Core upload grants;
- load current Core Work policy, mapping version or revocation epoch;
- derive identity from an authenticated Core transport;
- mount a route in Core :8000;
- prove cross-store atomicity with the Work 28 upload ledger;
- authorize filesystem publication or recovery;
- register or activate MCP 8030 tools.

The caller must supply binding data from a trusted Core-side authorization path. The store cannot turn caller-supplied fields into trusted authority. The separate Core grant/policy revalidation protocol and crash recovery across the permit store and upload ledger remain required before runtime wiring.

## Validation

The new tests are committed but their exact-SHA CI run has not yet completed at the time of this record. Do not report this candidate as PASS until CI logs and exact source SHA are read back.

## Status

F03: PARTIAL IMPLEMENTATION CANDIDATE — atomic permit persistence only; overall F03 remains BLOCKED / NOT CORE-INTEGRATED.
F04 remains BLOCKED. Execution Gate CLOSED. Release NOT_RELEASED. PR #108 remains Draft / unmerged.
No service was started and no production state, filesystem root or ACL was changed.
