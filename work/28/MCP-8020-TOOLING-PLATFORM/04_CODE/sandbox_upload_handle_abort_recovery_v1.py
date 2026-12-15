"""Handle-only abort and restart recovery for Work 28 F02.

Isolated POSIX candidate. Requires the caller to supply explicit Core
authorization callbacks and a retained service-owned lock directory handle.
No path strings are used for filesystem authority.
"""
from __future__ import annotations

import os
import stat

from sandbox_upload_ledger_v2_migration import validate_v2_location


class HandleRecoveryError(RuntimeError):
    pass


def _row(ledger, upload_id):
    row = ledger.get(upload_id)
    if not row:
        raise HandleRecoveryError("upload session not found")
    return row


def _require_authorized(callback, row, operation):
    # Callback must validate grant, principal, Work, mapping, expiry,
    # policy version, revocation epoch and operation against this exact row.
    if callback(row, operation) is not True:
        raise HandleRecoveryError("fresh Core authorization denied")


def _location(row):
    staging_parent, staging_leaf, destination_parent, destination_leaf, identity = (
        validate_v2_location(row)
    )
    return staging_parent, staging_leaf, destination_parent, destination_leaf, identity


def _entry_identity(parent_fd, leaf):
    try:
        info = os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise HandleRecoveryError("filesystem entry is not a regular file")
    return (info.st_dev, info.st_ino)


def _entry_identity_at(work, parent, leaf):
    # A missing parent proves no destination entry exists beneath it. Unsafe,
    # inaccessible or non-directory parents still fail closed.
    try:
        with work.parent(parent, create=False) as parent_fd:
            return _entry_identity(parent_fd, leaf)
    except FileNotFoundError:
        return None


def _digest(work, fd, expected_bytes):
    digest, size = work.digest_fd(fd, max_bytes=expected_bytes)
    if size != expected_bytes:
        raise HandleRecoveryError("file size differs from ledger")
    return digest, size


def _persist_aborted(ledger, upload_id, outcome):
    # Commit terminal state, audit and quota release as one exact-row transaction.
    with ledger.lock, ledger.db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        current = connection.execute(
            "SELECT * FROM sessions WHERE upload_id=?", (upload_id,)
        ).fetchone()
        if not current:
            connection.rollback()
            raise HandleRecoveryError("upload row disappeared")
        if current["state"] != "ABORTING":
            connection.rollback()
            raise HandleRecoveryError("ledger state is not ABORTING")
        changed = connection.execute(
            "UPDATE sessions SET state='ABORTED' WHERE upload_id=? AND state='ABORTING'",
            (upload_id,),
        ).rowcount
        if changed != 1:
            connection.rollback()
            raise HandleRecoveryError("ABORTING transition did not affect exactly one row")
        released = connection.execute(
            "UPDATE quota SET reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-1 "
            "WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=1",
            (current["expected_bytes"], current["canonical_work_id"],
             current["expected_bytes"]),
        ).rowcount
        if released != 1:
            connection.rollback()
            raise HandleRecoveryError("quota reservation missing or inconsistent; refusing ABORTED")
        ledger.audit(connection, "ABORTED", dict(current), outcome,
                     current["received_bytes"], current["expected_sha256"])
        connection.commit()


def abort_handle_upload(*, adapter, lock_directory_fd, upload_id, ledger,
                        authorize_abort):
    """UPLOADING -> ABORTING -> ABORTED under the shared upload lock."""
    with adapter_lock(adapter, lock_directory_fd, upload_id):
        row = _row(ledger, upload_id)
        _require_authorized(authorize_abort, row, "abort")
        if row.get("state") == "ABORTED":
            return {"upload_id": upload_id, "state": "ABORTED", "idempotent": True}
        if row.get("state") != "UPLOADING":
            raise HandleRecoveryError("only UPLOADING sessions may be aborted")
        sp, sl, dp, dl, staging_identity = _location(row)
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            if _entry_identity_at(work, dp, dl) is not None:
                raise HandleRecoveryError("destination exists; abort is forbidden")
            with work.parent(sp, create=False) as staging_fd:
                fd, identity = work.open_regular(
                    staging_fd, sl, os.O_RDONLY, expected_identity=staging_identity
                )
                os.close(fd)
                if identity != staging_identity:
                    raise HandleRecoveryError("staging identity mismatch")
            # Durable intent precedes filesystem cleanup. Quota remains reserved.
            ledger.transition(upload_id, "UPLOADING", "ABORTING", "ABORT_INTENT")
            with work.parent(sp, create=False) as staging_fd:
                work.unlink_regular(staging_fd, sl, staging_identity)
                work.flush_directory(staging_fd)
            _persist_aborted(ledger, upload_id, "ABORT_CLEANUP_VERIFIED")
        return {"upload_id": upload_id, "state": "ABORTED", "cleanup_verified": True}


class adapter_lock:
    """Context manager wrapper keeps lock acquisition identical across lifecycle ops."""
    def __init__(self, adapter, lock_directory_fd, upload_id):
        self.adapter = adapter
        self.lock_directory_fd = lock_directory_fd
        self.upload_id = upload_id
        self._context = None

    def __enter__(self):
        from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
        self._context = PosixWorkHandle.lock_upload(self.lock_directory_fd, self.upload_id)
        return self._context.__enter__()

    def __exit__(self, exc_type, exc, tb):
        return self._context.__exit__(exc_type, exc, tb)


def recover_aborting_handle_upload(*, adapter, lock_directory_fd, upload_id,
                                   ledger, authorize_recovery):
    """Complete ABORTING after restart; missing staging is the unlink crash window."""
    with adapter_lock(adapter, lock_directory_fd, upload_id):
        row = _row(ledger, upload_id)
        _require_authorized(authorize_recovery, row, "recover_abort")
        if row.get("state") == "ABORTED":
            return {"upload_id": upload_id, "state": "ABORTED", "idempotent": True}
        if row.get("state") != "ABORTING":
            raise HandleRecoveryError("only ABORTING sessions may use abort recovery")
        sp, sl, dp, dl, staging_identity = _location(row)
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            if _entry_identity_at(work, dp, dl) is not None:
                raise HandleRecoveryError("destination exists during abort recovery")
            try:
                with work.parent(sp, create=False) as staging_fd:
                    current = _entry_identity(staging_fd, sl)
                    if current is not None:
                        if current != staging_identity:
                            raise HandleRecoveryError("staging identity changed during abort recovery")
                        work.unlink_regular(staging_fd, sl, staging_identity)
                        work.flush_directory(staging_fd)
            except FileNotFoundError:
                # ABORTING is the only state where missing staging ancestry is
                # accepted as the crash-after-cleanup window.
                pass
            _persist_aborted(ledger, upload_id, "ABORT_RECOVERED")
        return {"upload_id": upload_id, "state": "ABORTED", "recovered": True}


def _persist_recovered_completed(ledger, row, final_identity, digest, size):
    # This transaction mirrors the verified V2 publication plan's atomic
    # COMPLETED + final identity + audit + quota release semantics.
    with ledger.lock, ledger.db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        current = connection.execute(
            "SELECT * FROM sessions WHERE upload_id=?", (row["upload_id"],)
        ).fetchone()
        if not current:
            connection.rollback()
            raise HandleRecoveryError("upload row disappeared")
        if current["state"] != "FINALIZING":
            connection.rollback()
            raise HandleRecoveryError("ledger state is not FINALIZING")
        if size != current["expected_bytes"] or digest != current["expected_sha256"]:
            connection.rollback()
            raise HandleRecoveryError("verified bytes differ from ledger receipt")
        device, inode = final_identity
        if (isinstance(device, bool) or not isinstance(device, int) or device < 0
                or isinstance(inode, bool) or not isinstance(inode, int) or inode <= 0):
            connection.rollback()
            raise HandleRecoveryError("invalid final object identity")
        connection.execute(
            "UPDATE sessions SET state='COMPLETED',completed_sha256=?,"
            "final_device=?,final_inode=? WHERE upload_id=? AND state='FINALIZING'",
            (digest, device, inode, row["upload_id"]),
        )
        if connection.execute("SELECT changes()").fetchone()[0] != 1:
            connection.rollback()
            raise HandleRecoveryError("FINALIZING transition did not affect exactly one row")
        ledger.audit(connection, "COMPLETED", dict(current), "RECOVERED",
                     current["received_bytes"], digest)
        released = connection.execute(
            "UPDATE quota SET reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-1 "
            "WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=1",
            (current["expected_bytes"], current["canonical_work_id"],
             current["expected_bytes"]),
        ).rowcount
        if released != 1:
            connection.rollback()
            raise HandleRecoveryError("quota reservation missing or inconsistent; refusing COMPLETED")
        connection.commit()


def recover_finalizing_handle_upload(*, adapter, lock_directory_fd, upload_id,
                                     ledger, authorize_recovery):
    """Reconcile FINALIZING only with explicit Core recovery authorization."""
    with adapter_lock(adapter, lock_directory_fd, upload_id):
        row = _row(ledger, upload_id)
        _require_authorized(authorize_recovery, row, "recover_finalize")
        if row.get("state") == "COMPLETED":
            return {"upload_id": upload_id, "state": "COMPLETED", "idempotent": True}
        if row.get("state") != "FINALIZING":
            raise HandleRecoveryError("only FINALIZING sessions may use finalize recovery")
        sp, sl, dp, dl, staging_identity = _location(row)
        expected_bytes = row.get("expected_bytes")
        expected_digest = row.get("expected_sha256")
        if (isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int)
                or expected_bytes < 0 or not isinstance(expected_digest, str)
                or len(expected_digest) != 64
                or any(c not in "0123456789abcdef" for c in expected_digest)):
            raise HandleRecoveryError("invalid expected digest or size")

        with adapter.work(row["sandbox_work_id"], create=False) as work:
            with work.parent(dp, create=True) as destination_fd:
                final_identity = _entry_identity(destination_fd, dl)
                if final_identity is not None:
                    recorded = (row.get("final_device"), row.get("final_inode"))
                    if recorded != (None, None) and recorded != final_identity:
                        raise HandleRecoveryError("destination identity conflicts with ledger")
                    if recorded == (None, None):
                        # POSIX promote_no_replace is an atomic hard-link, not rename.
                        # A crash after link creation but before staging unlink leaves
                        # two names for the SAME inode; accept only that exact pair.
                        try:
                            with work.parent(sp, create=False) as staging_check_fd:
                                staging_identity_now = _entry_identity(staging_check_fd, sl)
                                if (staging_identity_now is not None
                                        and staging_identity_now != final_identity):
                                    raise HandleRecoveryError(
                                        "unrecorded destination does not match staging inode"
                                    )
                        except FileNotFoundError:
                            # Missing staging is the valid crash-after-unlink window.
                            pass
                    final_fd, opened_identity = work.open_regular(
                        destination_fd, dl, os.O_RDONLY,
                        expected_identity=final_identity,
                    )
                    try:
                        digest, size = _digest(work, final_fd, expected_bytes)
                    finally:
                        os.close(final_fd)
                    if digest != expected_digest:
                        raise HandleRecoveryError("existing destination digest mismatch")
                else:
                    with work.parent(sp, create=False) as staging_fd:
                        staging_fd_handle, opened_identity = work.open_regular(
                            staging_fd, sl, os.O_RDONLY,
                            expected_identity=staging_identity,
                        )
                        try:
                            digest, size = _digest(work, staging_fd_handle, expected_bytes)
                            if digest != expected_digest:
                                raise HandleRecoveryError("staging digest mismatch")
                        finally:
                            os.close(staging_fd_handle)
                        final_identity = work.promote_no_replace(
                            staging_fd, sl, staging_identity, destination_fd, dl
                        )
                        work.flush_directory(destination_fd)
                    final_fd, opened_identity = work.open_regular(
                        destination_fd, dl, os.O_RDONLY,
                        expected_identity=final_identity,
                    )
                    try:
                        digest, size = _digest(work, final_fd, expected_bytes)
                    finally:
                        os.close(final_fd)
                    if digest != expected_digest:
                        raise HandleRecoveryError("promoted destination readback mismatch")

            # A crash after promotion can leave staging present; remove only
            # the exact original inode after the destination is durably verified.
            try:
                with work.parent(sp, create=False) as staging_fd:
                    current_staging = _entry_identity(staging_fd, sl)
                    if current_staging is not None:
                        if current_staging != staging_identity:
                            raise HandleRecoveryError("staging identity changed after promotion")
                        work.unlink_regular(staging_fd, sl, staging_identity)
                        work.flush_directory(staging_fd)
            except FileNotFoundError:
                # A verified destination is sufficient when the staging parent
                # was already removed after a prior cleanup attempt.
                pass

        _persist_recovered_completed(ledger, row, final_identity, digest, size)
        return {"upload_id": upload_id, "state": "COMPLETED",
                "recovered": True, "readback_verified": True,
                "bytes": size, "sha256": digest}
