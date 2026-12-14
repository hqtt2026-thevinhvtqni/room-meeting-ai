# Work 28 — F05 chunk-boundary remediation evidence

- Date: 2026-12-14
- Work status: ACTIVE / INTEGRATION BLOCKED / NOT RELEASED
- Execution Gate: CLOSED
- PR: #78, OPEN / DRAFT / UNMERGED
- Branch: `xu/w28-f02-tests-20261124`

## READ / TRACE

Reviewed the candidate upload engine and its component tests at the PR branch before editing. The chunk path bounded payload size by global/Core grant limits and bounded indices by the grant maximum, but did not enforce the persisted session `chunk_size` and `chunk_count`. Finalization requires the exact declared chunk count, so malformed chunk sizing could leave a session unable to finalize while retaining quota.

## BUILD

- Source file: `04_CODE/sandbox_binary_upload_v1.py`
- Source commit: `7adad5c1d5264728245548ba810540dd9ed2e3bc`
- Source blob after edit: `09a8154405beef9dd5cd1174ed27252b6e49addb`
- Test file: `05_TEST/test_sandbox_binary_upload_v1.py`
- Test commit: `ed1bd4518a695d6e75b6cbba51a73220de450126`
- Test blob after edit: `feab00d12428ad4a5cb2b93c46cc6a480e476ad7`

The chunk operation now enforces:
1. Index is less than the persisted session chunk count.
2. Payload length does not exceed the persisted negotiated chunk size.
3. Every non-final chunk covers exactly the negotiated chunk size.
4. The final chunk covers exactly the remaining declared bytes.
5. Zero-byte uploads retain a zero-chunk path and are finalized by the existing full-file digest check.
6. Identical accepted chunk retries remain idempotent.

Six focused tests were added for oversized first chunk, short non-final chunk, extra index, final-chunk exact sizing, zero-byte upload, and identical retry.

## VERIFY / LIMITATIONS

- GitHub confirmed both file update commits and the PR head advanced to `ed1bd4518a695d6e75b6cbba51a73220de450126`.
- Exact-SHA workflow lookup for push and pull_request events returned no workflow runs at the time of this record.
- The workflow definition is active and includes a native Windows binary-upload test job on the candidate branch; execution has not been evidenced.
- Tests have NOT been executed in this environment. No PASS is claimed.
- F05 is SOURCE-REMEDIATED / TEST-UNVERIFIED, not accepted.
- F01–F04 remain open. Candidate/canonical branch divergence and controlled journal reconciliation remain blockers.
- No merge, registration, deployment, live Sandbox upload, or release authorization is performed by this change.

## NEXT

Run the six new boundary tests plus the complete component suite on exact HEAD in CI; obtain independent An QA and Ka security review; then continue F01/F02/F03/F04 remediation without reconciling journals by blind merge or overwrite.
