# WP-21-CONTRACT-04 — Evidence Integrity Verification

Status: IMPLEMENTED AS OFFLINE UTILITY / EXECUTION NOT RUN
Scope: verify local evidence bytes and cross-record consistency. No runtime calls.

## Checks implemented
- SHA-256 recomputation over actual file bytes.
- Resolve `file:relative/path` only within an explicit evidence root.
- Reject absolute paths, parent traversal, unsupported schemes, missing files and resolved paths outside the evidence root (including symlink escapes).
- Detect duplicate record IDs.
- Verify evaluation → candidate reference and digest.
- Verify gate → candidate/evaluation reference consistency.
- Verify promotion → accepted gate, matching evaluation and candidate digest.
- Verify rollback target version/digest exists in the supplied candidate lineage.

## Run
From this directory, with the optional `jsonschema` dependency installed:

    python -m unittest -v test_lifecycle_evidence_v02.py

The module is standard-library only; the JSON Schema dependency is not required for these evidence-integrity tests.

## Limits / non-claims
- This utility checks only records and files explicitly supplied by the caller.
- A missing rollback target in the supplied bundle is a failure to establish lineage, not proof that no known-good artifact exists elsewhere.
- It cannot authenticate identities, approvals, GitHub provenance, remote evidence URIs, benchmark origin, Registry state, CAS behavior, or Work 70 authorization.
- It does not create lifecycle events, update Registry pointers, promote, rollback, or connect to ROOM-HOP runtime.
- Execution, fixture results and independent QE remain NOT VERIFIED until run in a controlled Python environment.
