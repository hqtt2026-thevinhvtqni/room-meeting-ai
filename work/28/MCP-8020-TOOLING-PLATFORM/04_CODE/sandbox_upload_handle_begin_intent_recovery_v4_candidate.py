"""F02 PREPARED-BEGIN recovery candidate v4.

Fixes the v3 false-absence defect by separating context entry (Work/parent
availability) from leaf inspection. Only ENOENT from os.stat of the exact leaf
relative to an already-open validated parent FD means staging absence.

Sandbox candidate only; requires F01-approved retained roots and fresh Core
recover_begin authorization. Not service-wired or execution-verified.
"""
from __future__ import annotations

import hashlib
import os
import stat
from contextlib import ExitStack

from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
from sandbox_upload_verified_authority_v1 import VerifiedUploadAuthorityContext, VerifiedUploadAuthorityError


class PreparedBeginRecoveryError(RuntimeError):
    pass


class PreparedBeginWorkUnavailable(PreparedBeginRecoveryError):
    pass


class PreparedBeginParentUnavailable(PreparedBeginRecoveryError):
    pass


class PreparedBeginIoBlocked(PreparedBeginRecoveryError):
    pass


class PreparedBeginIdentityMismatch(PreparedBeginRecoveryError):
    pass


class PreparedBeginQuarantineRequired(PreparedBeginRecoveryError):
    pass


def _entry_identity(parent_fd: int, leaf: str):
    """Return None only when this exact leaf is absent under an open parent FD."""
    try:
        info = os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except (PermissionError, OSError) as exc:
        raise PreparedBeginIoBlocked("cannot inspect staging leaf") from exc
    if not stat.S_ISREG(info.st_mode):
        raise PreparedBeginIdentityMismatch("staging locator is not a regular file")
    return (info.st_dev, info.st_ino)


def recover_prepared_begin_intent_v4(
    *, adapter, lock_directory_fd: int, intent_id: str, ledger,
    authorize_recovery,
):
    """Clean exact recorded staging identity, or prove leaf absence, then abort."""
    initial = ledger.get_intent(intent_id)
    if not isinstance(initial, dict) or initial.get("state") != "PREPARED":
        raise PreparedBeginRecoveryError("begin intent missing or not PREPARED")

    principal = initial.get("principal_id")
    work_id = initial.get("canonical_work_id")
    key = initial.get("idempotency_key")
    if not all(isinstance(x, str) and x for x in (principal, work_id, key)):
        raise PreparedBeginRecoveryError("invalid begin intent authority tuple")
    lock_name = "begin:" + hashlib.sha256(
        (principal + "\0" + work_id + "\0" + key).encode()
    ).hexdigest()

    with PosixWorkHandle.lock_upload(lock_directory_fd, lock_name):
        row = ledger.get_intent(intent_id)
        if not isinstance(row, dict) or row.get("state") != "PREPARED":
            raise PreparedBeginRecoveryError("begin intent changed before recovery lock")
        # The row may have changed between the pre-lock lookup (used only to
        # derive the serialization key) and this locked read. Never continue
        # under a lock derived from a different authority tuple.
        if any(row.get(field) != initial.get(field)
               for field in ("principal_id", "canonical_work_id", "idempotency_key")):
            raise PreparedBeginRecoveryError(
                "begin intent authority tuple changed before recovery lock"
            )

        # Authorization must precede every Work/parent/leaf filesystem operation.
        try:
            authority = VerifiedUploadAuthorityContext.from_core_result(
                authorize_recovery(row, "recover_begin")
            )
            authority.assert_matches_ledger_row(row)
        except VerifiedUploadAuthorityError as exc:
            raise PreparedBeginRecoveryError("fresh Core recover_begin authority context rejected") from exc
        if ledger.by_key(principal, work_id, key) is not None:
            raise PreparedBeginRecoveryError("PREPARED intent conflicts with committed session")

        upload_id = row.get("upload_id")
        sandbox_work_id = row.get("sandbox_work_id")
        parent = row.get("staging_parent")
        leaf = row.get("staging_leaf")
        if (not isinstance(upload_id, str) or not upload_id
                or not isinstance(sandbox_work_id, str) or not sandbox_work_id
                or parent != ".upload-staging"
                or not isinstance(leaf, str) or leaf != upload_id + ".part"
                or "/" in leaf or "\\" in leaf):
            raise PreparedBeginRecoveryError("invalid persisted staging locator")

        recorded = (row.get("staging_device"), row.get("staging_inode"))
        if recorded != (None, None):
            if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in recorded):
                raise PreparedBeginRecoveryError("invalid recorded staging identity")

        # Enter Work separately so only an __enter__ failure maps to WORK_UNAVAILABLE.
        with ExitStack() as stack:
            try:
                work = stack.enter_context(adapter.work(sandbox_work_id, create=False))
            except FileNotFoundError as exc:
                raise PreparedBeginWorkUnavailable("WORK_UNAVAILABLE") from exc
            except (PermissionError, OSError) as exc:
                raise PreparedBeginIoBlocked("cannot open Work root") from exc

            # Ensure the fixed staging parent under the validated Work handle. If absent, create_child_dir fsyncs its parent before inspection. No catch surrounds leaf inspection or cleanup.
            try:
                parent_fd = stack.enter_context(work.parent(parent, create=True))
            except FileNotFoundError as exc:
                raise PreparedBeginParentUnavailable("PARENT_UNAVAILABLE") from exc
            except (PermissionError, OSError) as exc:
                raise PreparedBeginIoBlocked("cannot open staging parent") from exc

            actual = _entry_identity(parent_fd, leaf)
            if actual is None:
                outcome = "RECOVERED_STAGING_ABSENT"
            else:
                if recorded == (None, None):
                    raise PreparedBeginQuarantineRequired(
                        "UNBOUND_OBJECT_QUARANTINE_REQUIRED"
                    )
                if actual != recorded:
                    raise PreparedBeginIdentityMismatch("IDENTITY_MISMATCH")
                try:
                    work.unlink_regular(parent_fd, leaf, recorded)
                except (PermissionError, OSError) as exc:
                    raise PreparedBeginIoBlocked(
                        "identity cleanup or parent durability flush failed"
                    ) from exc
                outcome = "RECOVERED_STAGING_CLEANUP_DURABLE"

            # Absence is durable only after this validated parent is flushed too:
            # a prior unlink may have removed the leaf but failed its directory fsync.
            try:
                work.flush_directory(parent_fd)
            except (PermissionError, OSError) as exc:
                raise PreparedBeginIoBlocked(
                    "staging parent durability flush failed"
                ) from exc

        # Ledger owns one atomic conditional PREPARED -> terminal + quota release.
        # If this transaction fails, the durable intent remains available for retry.
        return ledger.abort_begin_intent(intent_id, outcome, authority_context=authority)
