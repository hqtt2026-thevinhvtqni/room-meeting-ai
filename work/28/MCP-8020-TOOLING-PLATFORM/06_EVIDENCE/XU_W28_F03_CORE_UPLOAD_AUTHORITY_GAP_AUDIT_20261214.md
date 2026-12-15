# Work 28 — F03 Core Upload Authority Gap Audit
Date: 2026-12-14
Classification: SOURCE REVIEW / BLOCKED
Branch: `xu/w28-f02-integration-candidate-20261214`
Reviewed candidate baseline: `7ded53eb3807626274c741603664c4efe85cdfd3`
Scope: Core authority and existing Work 28 authorization adapter only.

## 1. Result
F03 remains **BLOCKED**. Existing Core authority proves enrolled service identity and Work-level allowlisting, and supports short-lived generic execution grants with server-side token validation/revocation. It does not yet prove a dedicated upload capability, upload-specific scope, byte/quota constraints, destination mapping binding, or an atomic one-time finalize permit.

No upload grant is issued, no Core API is changed, and no MCP tool is enabled by this audit.

## 2. Source evidence inspected
- `core/execution_authority/authority.py`
  - `authenticate()`: validates an enrolled credential against SHA-256 digests.
  - `is_identity_allowed_for_work()`: checks membership in Work `allowed_identities`.
  - `issue_grant()`: issues a generic Work-scoped grant with purpose, expiry and token hash.
  - `validate_grant_token()`: validates active state and token hash.
  - `revoke_grant()`: appends a revoke record.
  - Grant records contain Work identity and generic purpose; no upload capability schema is enforced here.
- `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/mcp8020_core_authority_authorizer_v1.py`
  - Bridges authenticated caller to generic Work allowlist.
  - Explicitly staged and not wired into MCP registration.
- `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/mcp8020_core_execution_session_v1.py`
  - Generic Work-scoped grant session; validates before recording a run.
  - Explicitly not wired into MCP registration or v54 catalog.
- `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/mcp8020_authorized_execution_adapter_v1.py`
  - Existing adapter is for Python execution snapshot/runtime, not binary upload.
  - Injects trusted caller, authorizer, snapshot provider and runtime; it does not implement upload lifecycle.
- `work/28/MCP-8020-TOOLING-PLATFORM/04_CODE/mcp8020_execution_contract_v1.py`
  - Validates Python execution request shape only; not an upload authorization boundary.

## 3. Missing security bindings
The reviewed source does not establish all of the following upload-specific checks:
1. Dedicated capability/action such as `sandbox.file.upload`, distinct from generic Work execution authorization.
2. Grant bound to authenticated transport principal and canonical Work identity, with server-side provenance (not caller-supplied identity).
3. Explicit allowed destination or destination-mapping ID + immutable mapping version.
4. Maximum bytes, maximum active uploads, expiry and policy version bound into the grant.
5. Revocation epoch/current authorization re-check on BEGIN, every CHUNK, FINALIZE, ABORT and recovery.
6. A single-use, atomic FINALIZE permit or equivalent idempotent commit authorization preventing replay/double publication.
7. Audit events linking grant, principal, Work, upload ID, destination, byte count, SHA-256, outcome and revocation state.
8. A transport-to-Core integration that obtains trusted caller identity from authenticated MCP 8030 middleware and never from tool arguments.

## 4. Required implementation sequence
- Define Core-owned upload grant schema and capability policy; do not overload generic execution purpose as an authorization boundary.
- Add issue/validate/revoke operations with atomic state transitions and append-only audit.
- Bind grant to transport principal, canonical Work, destination mapping/version, byte/quota ceilings, expiry, policy version and revocation epoch.
- Define one-time FINALIZE permit semantics with atomic consume/commit and safe idempotent replay behavior.
- Add negative tests: wrong principal, wrong Work, wrong destination/mapping version, expired/revoked grant, stale revocation epoch, quota excess, oversized upload, replayed finalize permit, concurrent finalize, malformed/forged caller context.
- Only then wire server-side MCP 8030 handlers; public tool arguments must not be able to supply trusted principal, grant status, or authorization booleans.
- Prove binary streaming and byte/SHA integrity with Grok and Manus through the same deployed MCP 8030 instance and same Work grant policy.

## 5. Explicit non-claims
- No dedicated upload grant exists in the inspected code.
- No upload-specific Core permit is implemented or tested.
- No MCP 8030 upload handler is wired by this work.
- No deployed runtime or binary E2E was exercised.
- This is static source inspection, not independent security review or runtime acceptance.

## 6. Gate decision
**F03 = BLOCKED. Execution Gate = CLOSED. Release = NOT_RELEASED.**
Do not merge PR #108 or enable upload based on this audit.
