# WP-CO-05 — W14 Credential Transport Hardening Handoff
Date: 2026-12-09

## Disposition

PARTIAL. The changes in this document harden credential-bearing HTTP destinations in the W14 candidate. They do not establish live Core/W14 runtime connectivity, W10 ingress, Windows immutable-workspace enforcement, or end-to-end execution. R-04 remains NOT PASS and the dispatch lease gate remains fail-closed.

## Candidate identity

- Repository: `hqtt2026-thevinhvtqni/room-meeting-ai`
- Branch: `work/wp-co05-r04-build-20261208`
- Tested code commit: `5cfffbb386ad931db7f46f9239942a5d1494c7da`
- Subsequent evidence-doc commit: `dc212955231f9baf4359ef5db95fde6ce72602ed`
- Core candidate remains separate: `work/wp-co05-core-authority-reconcile-20261208` at `750ad371d8f44a8cf344eec0a7b79fb960ed3975`
- W10 contract candidate remains separate in `hqtt2026-thevinhvtqni/Computer-Agent`: `work/wp-co05-w10-adapter-contract-20261208` at `78be589078c56d9f7d5b831498312f24f4f3f4c9`

## Changes made

1. Added `execution_host/core_url.py`:
   - Accepts HTTPS destinations.
   - Accepts plain HTTP only for localhost / loopback IP.
   - Rejects malformed URL, userinfo, query and fragment.
   - Uses a redirect handler that refuses redirects.
2. Updated `execution_host/wee_bridge.py`:
   - Validates Core URL before sending `X-ROOM-HOP-SERVICE-CREDENTIAL`.
   - Uses the no-redirect opener for Core grant issuance.
   - Validates W14 destination before sending W14 bearer token.
   - Uses the no-redirect opener for W14 execution requests.
3. Updated `execution_host/core_grant.py`:
   - Uses the same URL validation and redirect refusal before sending Core grant bearer token.
4. Added tests:
   - `tests/test_w14_core_url.py`
   - `tests/test_w14_wee_bridge_core_url.py`
   - Updated `tests/test_w14_core_grant.py` to mock the safe opener.
5. Updated `CORE_EXECUTION_AUTHORITY_V1_2_DEPLOYMENT.md`:
   - Corrected `ROOM_HOP_CORE_URL` environment variable.
   - Requires `room_hop_execute` in allowed purposes for the current bridge.
   - Explicitly records that W14's raw command tuple is not yet proven to map one-to-one to Core's allowed operation list.
   - Keeps the immutable workspace lease gate and release blockers explicit.
6. Added focused GitHub Actions workflow:
   `.github/workflows/wp-co05-w14-core-transport.yml`

## Evidence / verification

GitHub Actions run `48175356098` checked out exact code commit
`5cfffbb386ad931db7f46f9239942a5d1494c7da` and completed SUCCESS.

- Job: `focused-transport-tests`
- Python: 3.12.16
- Test command: `pytest -q tests/test_w14_core_url.py tests/test_w14_core_grant.py tests/test_w14_wee_bridge_core_url.py`
- Result: **22 passed in 0.14s**
- Skips: 0
- Warnings in test step: none reported

GitHub Actions job logs and step summaries were read back. This is focused Linux CI only; it is not Windows ACL/Job Object evidence and not full regression.

Read-back from GitHub at tested code commit confirmed these blob IDs:

- `execution_host/core_url.py`: `fc8c516c729efd339d5b2684ab75b093f13143d8`
- `execution_host/core_grant.py`: `b40d4fb4a6b84007733879e81e6db143b091a9f5`
- `execution_host/wee_bridge.py`: `259b8b8c1d218e5f9804a1572fafdf05f4835c8d`
- `tests/test_w14_core_url.py`: `5e2046c5240fbba02fba8ad64ce583a64f6b61a3`
- `tests/test_w14_core_grant.py`: `a12d453ef2b8dbe652140aeabcc07e8842e05281`
- `tests/test_w14_wee_bridge_core_url.py`: `491216a47d85744b7407c94860db41039158ef0b`
- `CORE_EXECUTION_AUTHORITY_V1_2_DEPLOYMENT.md`: `aef9f122a68cb1d89d2939ceeb05f5f128146d54`
- workflow: `01ba45fbd246f4eda19967ec27434f8da65ff1a5`

No local pytest run was performed in this session.

## Remaining blockers — unchanged

- Core candidate configuration and live :8000 endpoint have not been provisioned or probed.
- W14 :8031 has not been started or probed.
- Core/W14 credential values and production Work policy are not present; no secret was created or copied.
- W14 operation-to-command enforcement is not complete.
- Windows Workspace Lease Broker, restricted token, ACL and protected namespace enforcement are not implemented/verified.
- W10 remote source does not match the local checkout expected by the owner. W10 API remains HTTP `/agent/execute`; the new W10 parser is not an authenticated ingress. No Named Pipe ingress, Job Object integration or route-bypass closure is proven.
- Windows 10 build 19045 ACL/path/race/crash/process-tree tests are NOT RUN.
- Core → W14 → Broker → W10 live integration is NOT RUN.

## Safety and custody

No merge, deployment, service restart, local PC checkout modification, W10 checkout ownership workaround, force-push, or production credential provisioning was performed. The W14 immutable workspace lease gate remains fail-closed before dispatch ledger claim and process launch.
