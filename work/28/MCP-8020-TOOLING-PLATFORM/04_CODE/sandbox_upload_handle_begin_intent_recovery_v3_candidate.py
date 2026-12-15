"""Legacy PREPARED-BEGIN recovery V3 — SUPERSEDED / NOT COMPATIBLE WITH LEDGER AUTHORITY V2.

Do not call this module. The current ledger requires a fresh typed Core
recover_begin context for the atomic intent-abort/quota-release mutation.
Use sandbox_upload_handle_begin_intent_recovery_v4_candidate.py.
"""

This is isolated Sandbox code. It requires a fresh Core recover_begin decision,
the same idempotency lock as BEGIN, and an F01-approved retained POSIX root.
An unbound staging entry is quarantined; cleanup never uses filename alone.
"""
from __future__ import annotations

import hashlib
import os
import stat

from sandbox_upload_posix_adapter_v1 import PosixWorkHandle


class PreparedBeginRecoveryError(RuntimeError):
    pass


class PreparedBeginQuarantineRequired(PreparedBeginRecoveryError):
    pass


def _entry_identity(parent_fd: int, leaf: str):
    try:
        info = os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise PreparedBeginRecoveryError("staging locator is not a regular file")
    return (info.st_dev, info.st_ino)


def recover_prepared_begin_intent_v3(
    *, adapter, lock_directory_fd: int, intent_id: str, ledger,
    authorize_recovery,
):
    """Remove only a known staging inode, then abort the PREPARED reservation."""
    initial = ledger.get_intent(intent_id)
    if not isinstance(initial, dict):
        raise PreparedBeginRecoveryError("begin intent not found")
    if initial.get("state") != "PREPARED":
        raise PreparedBeginRecoveryError("begin intent is not PREPARED")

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
        if authorize_recovery(row, "recover_begin") is not True:
            raise PreparedBeginRecoveryError("fresh Core recover_begin authorization denied")
        if ledger.by_key(principal, work_id, key) is not None:
            raise PreparedBeginRecoveryError("PREPARED intent conflicts with committed session")

        upload_id = row.get("upload_id")
        parent = row.get("staging_parent")
        leaf = row.get("staging_leaf")
        if (not isinstance(upload_id, str) or not upload_id
                or parent != ".upload-staging"
                or not isinstance(leaf, str) or leaf != upload_id + ".part"
                or "/" in leaf or "\\" in leaf):
            raise PreparedBeginRecoveryError("invalid persisted staging locator")

        recorded = (row.get("staging_device"), row.get("staging_inode"))
        if recorded != (None, None):
            if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in recorded):
                raise PreparedBeginRecoveryError("invalid recorded staging identity")

        actual = None
        try:
            with adapter.work(row["sandbox_work_id"], create=False) as work:
                try:
                    with work.parent(parent, create=False) as parent_fd:
                        actual = _entry_identity(parent_fd, leaf)
                        if actual is not None:
                            if recorded == (None, None):
                                raise PreparedBeginQuarantineRequired(
                                    "staging entry exists but PREPARED intent has no trusted inode; quarantine required"
                                )
                            if actual != recorded:
                                raise PreparedBeginRecoveryError("staging inode differs from PREPARED intent")
                            work.unlink_regular(parent_fd, leaf, recorded)
                            work.flush_directory(parent_fd)
                except FileNotFoundError:
                    actual = None
        except FileNotFoundError:
            actual = None

        # If no entry existed, or the exact recorded inode was durably removed,
        # the intent can now release its quota reservation atomically.
        return ledger.abort_begin_intent(
            intent_id,
            "RECOVERED_STAGING_ABSENT" if actual is None and recorded == (None, None)
            else "RECOVERED_STAGING_CLEANUP_VERIFIED",
        )
