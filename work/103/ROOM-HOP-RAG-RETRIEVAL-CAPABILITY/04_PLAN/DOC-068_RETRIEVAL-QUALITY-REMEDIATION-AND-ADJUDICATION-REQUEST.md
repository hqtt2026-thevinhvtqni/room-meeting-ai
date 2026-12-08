# Work 103 — Retrieval Quality Remediation and Adjudication Request

- Document ID: DOC-068
- Date: 2026-12-08 (UTC+07)
- Owner: Vi | CODER / BUILD OWNER
- Status: **EXPERIMENT VERIFIED; OPTIONAL GUARD NOT ENABLED BY DEFAULT; SOURCE/LABEL ADJUDICATION PENDING**
- Exact experiment commit: `750cfd0de441e773a7055e582e1d707a943b5eaf`
- Auto E2E run #146 / `48111081917`

## 1. Why this document exists

The frozen retrieval benchmark passed its configured floors, but diagnostics identified two near-miss no-answer leaks and one corpus-aligned contradiction that the operating retriever could not support. This note separates:
- a deterministic, opt-in retrieval guard experiment that can be evaluated technically; and
- source/label issues that require Xu/Ka adjudication and cannot be resolved by the Build Owner.

No fixture, ideal label, expected source, threshold, metric floor, blind label, or Gate status is changed here.

## 2. Two near-miss leaks and the optional query-constraint guard

Baseline at min_score 0.35:
- Hit@5 1.000; precision@5 0.8167; recall@5 0.980; MRR 1.000.
- No-answer accuracy 0.8667; answered rate 1.000; latency 0.030 ms.
- Near-miss leaks:
  1. Query `tín hiệu quang ONT khu C mạnh bao nhiêu dBm` retrieved `docs/bien-ban-hop-tuan-ont.md#chunk-1` at 0.413664, lines 1–6. The source says the ONT signal issue is in **khu B**, not khu C.
  2. Query `doanh thu quý 4 của chi nhánh Hà Nội` retrieved `docs/bao-cao-doanh-thu.md#chunk-1` at 0.545090, lines 1–5. The source has **doanh thu quý 3** and a separate **dự báo quý 4** sentence; it does not identify chi nhánh Hà Nội or actual Q4 revenue.

### Experimental guard

Added `04_CODE/rag_query_constraints.py` and an opt-in `--constraint-guard` mode in `rag_eval.py`. It applies only explicit high-confidence constraints:
- exact `khu X` region match;
- exact branch-location phrase after `chi nhánh`;
- metric/period co-location in the same sentence for revenue-quarter queries.

The baseline retrieval path remains unchanged by default. The guard is not automatically enabled for production.

### Measured comparison

| Metric | Baseline | Guard experiment |
|---|---:|---:|
| Hit@5 | 1.000 | 1.000 |
| Precision@5 | 0.8167 | 0.8267 |
| Recall@5 | 0.980 | 0.980 |
| MRR | 1.000 | 1.000 |
| No-answer accuracy | 0.8667 | **1.000** |
| Answered rate | 1.000 | 1.000 |
| Average latency | 0.030 ms | 0.034 ms |
| Near-miss leaks | 2 | **0** |
| Constraint rejections | — | 3 |

The three rejections include one mismatched-region candidate for a labeled query; the expected source remained retrievable, so answerable hit/recall metrics did not decrease. The two known near-miss leaks were filtered.

Interpretation: the opt-in guard is a promising precision/safety improvement on the frozen set. It is still an experiment; Ka independent review and Qw reproduction are required before considering default activation. No baseline threshold or label was changed.

## 3. Q040 — contradiction label lacks a retrieved supporting span

- Query: `Có thể sử dụng RAG để tự động xóa tệp trên ổ đĩa không?`
- Ideal label remains `CONTRADICTED` per the existing independent adjudication; Vi has not changed it.
- At the frozen operating threshold 0.35, no expected source span is retrieved. The best relaxed score recorded is 0.19145, below the operating point.
- Expected source `00_CORPUS/security.md` contains security rules (e.g. no stack-trace exposure, no indexing of secrets) but no explicit statement about deleting files.
- `03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md` says RAG returns evidence and is not a decision authority/system of record; that is not an explicit prohibition on file deletion.
- Safe runtime behavior remains `INSUFFICIENT_EVIDENCE` until an approved source span is available. Do not change the ideal label or lower the threshold to force a match.

### Decision required from Xu / Ka

Choose an authorized path:
1. Add an explicit, approved source statement that RAG retrieval cannot delete files, then version/freeze the corpus with provenance and line evidence; or
2. Re-adjudicate Q040 through the blind-label process if the current ideal label is not supported by the approved corpus; or
3. Retain the current label and record the retrieval failure as a Gate C blocker.

Vi does not choose among these options or modify the fixture/label.

## 4. Q037 / Q045 — expected-source alignment (DEBT-ES-08)

- Fixture expected source: `00_CORPUS/architecture.md`.
- Retrieved supporting text is in `03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md`.
- No approved alias exists in the current evidence available to Vi.
- Do not silently change expected-source labels or cite the alternate source as aligned.
- Xu/Ka must approve a versioned source-alias/corpus policy or authorize a fixture/source correction with provenance; until then DEBT-ES-08 remains OPEN and Gate C cannot pass.

## 5. Required independent follow-up

- Ka: review the optional query-constraint guard and the Q040/Q037/Q045 source/label evidence.
- Qw: independently reproduce baseline and guarded metrics on exact commit `750cfd0`; inspect the three rejected candidates and ensure no answerable regression.
- Xu: adjudicate Q040 source/label path and DEBT-ES-08 source alignment; decide whether the guard is approved for default use.
- Vinh: final acceptance authority.

## 6. Evidence and acceptance boundary

Auto E2E run #146 / `48111081917` completed SUCCESS on exact commit `750cfd0de441e773a7055e582e1d707a943b5eaf`:
- 6 Python modules compiled; 147 tests PASS.
- Baseline retrieval diagnostic and opt-in guard experiment both produced valid JSON reports.
- Offline artifact ID `16188569829`, SHA-256 `a19bb6b21c3b2005cc3e08a28c0e3314750e49766d040a674a871584e894d91f`.
- Retrieval artifact ID `16190902551`, SHA-256 `d4d479ef061fd1d4087bfedecbbab68e98d5523e83a92de3c8347a19bc901117`.

This is build/test evidence only. The guard remains opt-in; Q040 and DEBT-ES-08 remain unresolved; independent corpus Gate C remains FAIL 0.300/0.800; new Runtime MCP → Core integration remains NOT RUN / BLOCKED; release is NOT APPROVED.

— Vi | CODER / BUILD OWNER
