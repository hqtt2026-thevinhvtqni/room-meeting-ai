# WORK_MANIFEST — Work 33

- Work: 33 — ROOM-SHARED-FILE-EVIDENCE-HUB
- Branch: `work/33-room-hqtt-evidence-hub`
- Baseline: `6d7d3f154e83b5564803f6e9e159d73a6b4e9975`
- Status: **INTEGRATION BLOCKED / NOT ACCEPTED / NOT RELEASED**

## Candidate scope
- A: hardened local Evidence Store (atomic publication, full UUID, read-time SHA-256/size verification, immutable core metadata).
- B: Room HQTT adapter remains contract-only and fails closed; no real MCP/Core client is present.
- C: Gate state machine uses injected authority and defaults to deny all; no production Core-backed QE/Founder authentication is present.
- Tests: 7 local tests pass with warnings treated as errors.

## Open gates
1. Core authenticated-principal and action/resource policy contract.
2. Real MCP transport/client and negative authorization tests.
3. Core-backed GateAuthority for operator, QE and Founder roles.
4. Exact-commit CI and independent QE review.
5. Runtime Auto E2E from Room HQTT through Core/MCP to W33.
6. Vinh final acceptance.

No merge to main, provider connection, secrets, deployment, or PASS claim is authorized by this manifest.
