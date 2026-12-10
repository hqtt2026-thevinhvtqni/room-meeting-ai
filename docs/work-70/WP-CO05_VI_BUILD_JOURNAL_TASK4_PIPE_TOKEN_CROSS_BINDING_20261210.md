# VI BUILD JOURNAL — TASK 4 PIPE TOKEN CROSS-BINDING

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Audit finding

Cross-review of the SCM/process and Named Pipe claim models found a gap between
the design contract and the synthetic peer claim schema. The design requires the
Named Pipe impersonation token's identity to be compared with the process primary
token obtained from the retained process HANDLE, but the claim model represented
only one token AuthenticationId and did not carry the process-token user SID or
AuthenticationId. Therefore, the existing READY_FOR_REVIEW result could not
represent that cross-binding check.

## 2. Change

Extended `NamedPipePeerClaim` with:
- `process_token_user_sid`
- `process_token_authentication_id`

The synthetic assessment now:
- validates the process-token user SID as a bounded Windows SID;
- requires the process-token user SID to equal the impersonation-token user SID;
- requires both AuthenticationId claims to be present and bounded;
- rejects mismatched process-token and impersonation-token AuthenticationId values.

Added regressions for mismatched user SID, mismatched AuthenticationId, and malformed
process-token SID. Updated the SCM/Named Pipe binding design to explicitly state the
cross-comparison.

This remains caller-supplied synthetic consistency logic. It does not query process
primary token or pipe impersonation token and cannot authenticate a W14 peer.

## 3. Implementation and CI history

- Initial source change: `ef53501857f6ad64346b7f5722734f1e78bccc2a`.
- Regression tests: `108c154b2a2dd49a91b057ad745eb3296be89a3f`.
- Initial CI runs failed because the new dataclass fields were inserted before
  existing non-default fields. The failure was identified from the Ubuntu pytest
  collection log; no test failure was hidden or waived.
- Dataclass field-order correction: `00eb0d7d55600204c6a276a421263c641b3cdde1`.
- Updated design contract: `2de60b910c05779b4770b70a64cca03af573dfae`.
- Corrected source CI run: `48544531791`, head
  `00eb0d7d55600204c6a276a421263c641b3cdde1`.
  Ubuntu: SUCCESS. Windows: SUCCESS. Windows PowerShell parser, synthetic JUnit
  gate, fail-closed runner check and R-04 regression suite all completed SUCCESS.

The failed runs `48544396099` and `48544431877` remain part of the audit history;
they failed at test collection due to the dataclass declaration order and were
superseded by the corrected source run above.

## 4. Gate and non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Service SID type and exact privilege allowlist: unresolved.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

Hosted CI is not native LocalSystem acceptance. No SCM/token/pipe native provider,
service/account provisioning, privilege/ACL/DACL/registry change, privileged runner
execution, native acceptance, merge, deployment or gate opening was performed.

[KÝ: VI | CODER / BUILD OWNER]
