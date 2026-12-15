# Journal Entry Template — Work Record Filing

Append one block per activity to the Work's canonical execution journal, in
chronological order. Keep the exact heading structure so entries remain
machine-scannable.

```markdown
## <WORK>-<YYYYMMDD>-<SLUG>
- Work: <work id> — <work name>.
- Người thực hiện: <name / role>.
- Thời gian: <YYYY-MM-DDTHH:MM:SS+07:00> (UTC+07).
- Nguồn yêu cầu: <who requested what, verbatim where possible>.
- READ: <records and evidence read, with paths>.
- DECIDE: <decision taken and on what basis> (nếu có).
- BUILD: <files created/changed, with paths>.
- VERIFY: <commands run and their actual results; cite exit codes and counts>.
- Boundaries: <what was explicitly NOT done>.
- Status: <DONE | PASS | BLOCKED | DECISION | CHƯA XÁC MINH> <phạm vi của trạng thái>.
- Next: <bước tiếp theo, người phụ trách>.
```

## Rules

- Every status must be backed by the VERIFY line's evidence; without evidence
  the status is `CHƯA XÁC MINH`, never `PASS`.
- Evidence must be accessible: file path, commit SHA, command plus its real
  output summary, or test counts.
- Do not rewrite or reorder previous entries; append only.
- Sign-offs (`[KÝ: ...]`) belong to the owner of the entry and must not be
  added on behalf of someone else.
