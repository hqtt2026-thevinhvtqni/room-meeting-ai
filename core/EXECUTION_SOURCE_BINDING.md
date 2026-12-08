# Core Work source binding — v1

Core and W14 use the same deterministic workspace manifest algorithm, implemented in:
- `core.execution_source_digest.workspace_source_sha256` (Core grant issuance)
- `execution_host.source_digest.workspace_source_sha256` (W14 pre-dispatch enforcement)

The implementations are kept byte-for-byte aligned in the WP-CO-05 candidate branches. The SHA-256 input is a sorted manifest of relative UTF-8 POSIX paths, NUL separators, decimal byte lengths and exact file bytes. See W14 `execution_host/SOURCE_DIGEST.md` for the complete canonical manifest format and exclusions.

## Enforcement points

1. Core loads a Work policy and pins the configured `source_sha256` and policy revision.
2. At every grant issuance, Core hashes the actual configured `execution_workspace`; unavailable or mismatched content fails closed and no grant is issued.
3. W14 validates the live Core grant and hashes the same workspace again immediately before claiming the durable dispatch slot.
4. A mismatch at either point denies execution.

## Limit

These checks bind the policy to a content snapshot at grant time and W14 pre-dispatch time. They do not prevent mutation after W14 hashing and before a process opens a file. Handle-based enforcement (R-04) and adversarial TOCTOU testing remain mandatory before security acceptance.
