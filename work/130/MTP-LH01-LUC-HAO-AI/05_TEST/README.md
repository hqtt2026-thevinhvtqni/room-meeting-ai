# W130 DOC-007 integrity checks

Run from the repository root:

```bash
python -m pip install pytest
python -m pytest -q work/130/MTP-LH01-LUC-HAO-AI/05_TEST
```

This suite checks the candidate JSON artifact only: JSON loading, 68 unique case IDs,
the 60-position sexagenary sequence, six Xun mappings and boundaries, five
invalid/incomplete error expectations, and three fail-closed out-of-scope cases.

It does **not** execute a production Core Engine, convert timestamps to day pillars,
verify the source edition, approve a ruleset, or promote DOC-007 to Golden Test.
The DOC-007 status fields are intentionally preserved unchanged.
