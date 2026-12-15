# Work 21 Lifecycle Contract v0.2 Validator

## Run locally
Python 3.10+ is required. Install the optional dependency and run:

    python -m pip install -r requirements-validation.txt
    python validate_lifecycle_contracts_v02.py

The harness checks the Draft 2020-12 schema, one positive record for each of eight contract types, negative schema cases and selected cross-field semantic guardrails.

## Test inventory
15 unittest methods, including one test with eight positive subtests. Negative cases cover v0.1 schema version, unknown record type, malformed digest, malformed SemVer, missing benchmark digest, unknown properties and unverified promotion readback. Semantic checks cover evaluator independence, optimization leakage, candidate/baseline case alignment, false PASS, and promotion/rollback pointer readback (six semantic test methods).

## Boundaries
This is offline and read-only. It does not connect to ROOM-HOP runtime, Registry, Core Authority or Work 70; it does not execute promotion or rollback. Passing tests prove only the implemented rules for supplied fixtures. Evidence URI resolution, digest recomputation against actual artifacts, benchmark provenance, actor/approval authenticity, CAS behavior and real Registry readback remain NOT VERIFIED.

Status before local execution: TESTS AUTHORED / NOT RUN.
