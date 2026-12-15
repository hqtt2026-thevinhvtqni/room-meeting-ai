"""Handle-only abort/recovery adapter v3 using SQLite Ledger V2; parent-unavailable is fail-closed.

Isolated POSIX candidate. Caller supplies fresh Core authorization callbacks.
"""
from __future__ import annotations

import os
import stat

from sandbox_upload_posix_adapter_v1 import PosixWorkHandle
from sandbox_upload_verified_authority_v1 import VerifiedUploadAuthorityContext, VerifiedUploadAuthorityError
from sandbox_upload_ledger_v2_lifecycle_bridge_candidate import (
    LedgerLifecycleBridgeError,
    transition_abort_intent_v2,
    persist_abort_terminal_v2,
    recovery_authorization_v2,
)


class V2HandleRecoveryError(RuntimeError):
    pass


def _identity(parent_fd, leaf):
    try:
        st = os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(st.st_mode):
        raise V2HandleRecoveryError("entry is not a regular file")
    return (st.st_dev, st.st_ino)


def _assert_finalizing_binding(current, expected, *, final_identity=None):
    fields = (
        "upload_id", "grant_id", "session_id", "principal_id", "canonical_work_id",
        "sandbox_work_id", "mapping_id", "mapping_version", "policy_version",
        "revocation_epoch", "expires_at", "destination", "expected_bytes",
        "expected_sha256", "staging_parent", "staging_leaf", "staging_device",
        "staging_inode", "destination_parent", "destination_leaf",
    )
    if not isinstance(current, dict) or current.get("state") != "FINALIZING":
        raise V2HandleRecoveryError("FINALIZING session state changed during recovery")
    if any(current.get(field) != expected.get(field) for field in fields):
        raise V2HandleRecoveryError("FINALIZING upload authority or publication binding changed")
    expected_identity = (
        (expected.get("final_device"), expected.get("final_inode"))
        if final_identity is None else tuple(final_identity)
    )
    if (current.get("final_device"), current.get("final_inode")) != expected_identity:
        raise V2HandleRecoveryError("FINALIZING recorded publication identity changed")


def _paths(row):
    sp, sl = row["staging_parent"], row["staging_leaf"]
    dp, dl = row["destination_parent"], row["destination_leaf"]
    if not all(isinstance(x, str) for x in (sp, sl, dp, dl)) or not sl or not dl:
        raise V2HandleRecoveryError("invalid V2 logical location")
    return sp, sl, dp, dl


def _digest(work, parent_fd, leaf, identity, expected_bytes):
    fd, opened = work.open_regular(parent_fd, leaf, os.O_RDONLY, expected_identity=identity)
    try:
        digest, size = work.digest_fd(fd, max_bytes=expected_bytes)
        return digest, size, opened
    finally:
        os.close(fd)


def abort_handle_upload_v2(*, adapter, lock_directory_fd, upload_id, ledger, authorize_abort):
    with PosixWorkHandle.lock_upload(lock_directory_fd, upload_id):
        row = ledger.get(upload_id)
        if not isinstance(row, dict):
            raise V2HandleRecoveryError("upload not found")
        # Authorize before revealing even an idempotent terminal result.
        # A stale/revoked caller must not use ABORT as an upload-existence oracle.
        try:
            initial_authority = VerifiedUploadAuthorityContext.from_core_result(
                authorize_abort(row, "abort")
            )
            initial_authority.assert_matches_ledger_row(row)
        except VerifiedUploadAuthorityError as exc:
            raise V2HandleRecoveryError("fresh Core abort authority context rejected") from exc
        if row["state"] == "ABORTED":
            return {"upload_id": upload_id, "state": "ABORTED", "idempotent": True}
        if row["state"] != "UPLOADING":
            raise V2HandleRecoveryError("abort state denied")
        sp, sl, dp, dl = _paths(row)
        identity = (row["staging_device"], row["staging_inode"])
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            with work.parent(dp, create=False) as dst:
                if _identity(dst, dl) is not None:
                    raise V2HandleRecoveryError("destination exists; abort refused")
            with work.parent(sp, create=False) as src:
                if _identity(src, sl) != identity:
                    raise V2HandleRecoveryError("staging identity mismatch")
            transition_abort_intent_v2(
                ledger=ledger, upload_id=upload_id, authorize=authorize_abort
            )
            with work.parent(sp, create=False) as src:
                work.unlink_regular(src, sl, identity)
                work.flush_directory(src)
        persist_abort_terminal_v2(
            ledger=ledger, upload_id=upload_id, authorize=authorize_abort
        )
        return {"upload_id": upload_id, "state": "ABORTED", "cleanup_verified": True}


def recover_aborting_handle_upload_v2(*, adapter, lock_directory_fd, upload_id, ledger, authorize_recovery):
    with PosixWorkHandle.lock_upload(lock_directory_fd, upload_id):
        row, _authority = recovery_authorization_v2(
            ledger=ledger, upload_id=upload_id, authorize=authorize_recovery,
            operation="recover_abort",
        )
        sp, sl, dp, dl = _paths(row)
        identity = (row["staging_device"], row["staging_inode"])
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            with work.parent(dp, create=False) as dst:
                if _identity(dst, dl) is not None:
                    raise V2HandleRecoveryError("destination exists during abort recovery")
            # Parent-open failure is not proof that the exact staging leaf is absent.
            # Keep ABORTING and quota reserved unless the validated parent opens.
            with work.parent(sp, create=False) as src:
                current = _identity(src, sl)  # None means exact leaf ENOENT under this FD.
                if current is not None:
                    if current != identity:
                        raise V2HandleRecoveryError("staging inode changed")
                    work.unlink_regular(src, sl, identity)
                # Exact leaf ENOENT is not durable evidence by itself: a prior
                # unlink may have returned after its directory fsync failed.
                # Flush the validated parent even when the leaf is already absent.
                work.flush_directory(src)
        persist_abort_terminal_v2(
            ledger=ledger, upload_id=upload_id, authorize=authorize_recovery,
            outcome="RECOVERED",
        )
        return {"upload_id": upload_id, "state": "ABORTED", "recovered": True}


def recover_finalizing_handle_upload_v2(*, adapter, lock_directory_fd, upload_id, ledger, authorize_recovery):
    with PosixWorkHandle.lock_upload(lock_directory_fd, upload_id):
        row, _authority = recovery_authorization_v2(
            ledger=ledger, upload_id=upload_id, authorize=authorize_recovery,
            operation="recover_finalize",
        )
        sp, sl, dp, dl = _paths(row)
        staging_identity = (row["staging_device"], row["staging_inode"])
        expected_bytes, expected_sha = row["expected_bytes"], row["expected_sha256"]
        if (isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int)
                or expected_bytes < 0 or not isinstance(expected_sha, str)
                or len(expected_sha) != 64):
            raise V2HandleRecoveryError("invalid expected receipt")
        with adapter.work(row["sandbox_work_id"], create=False) as work:
            with work.parent(dp, create=False) as dst:
                final_identity = _identity(dst, dl)
                if final_identity is None:
                    recorded = (row.get("final_device"), row.get("final_inode"))
                    if recorded != (None, None):
                        raise V2HandleRecoveryError("ledger-bound destination is missing; refusing republish")
                    with work.parent(sp, create=False) as src:
                        digest, size, opened = _digest(work, src, sl, staging_identity, expected_bytes)
                        if opened != staging_identity or digest != expected_sha or size != expected_bytes:
                            raise V2HandleRecoveryError("staging receipt mismatch")
                        final_identity = work.promote_no_replace(src, sl, staging_identity, dst, dl)
                        work.flush_directory(dst)
                else:
                    recorded = (row.get("final_device"), row.get("final_inode"))
                    if recorded != (None, None) and recorded != final_identity:
                        raise V2HandleRecoveryError("destination identity conflicts with ledger")
                    with work.parent(sp, create=False) as src:
                        source_identity = _identity(src, sl)
                        # If the ledger has no published identity yet, the still-
                        # present staging name must anchor the exact same inode.
                        if recorded == (None, None) and source_identity != final_identity:
                            raise V2HandleRecoveryError("unrecorded destination lacks same-inode staging anchor")
                        if source_identity is not None and source_identity != final_identity:
                            raise V2HandleRecoveryError("destination and staging are different inodes")
                digest, size, opened = _digest(work, dst, dl, final_identity, expected_bytes)
                if opened != final_identity or digest != expected_sha or size != expected_bytes:
                    raise V2HandleRecoveryError("destination readback mismatch")
                # Make the destination directory entry durable before binding it.
                work.flush_directory(dst)
                # Persist identity before staging unlink. If the ledger already
                # contains it, the store method is idempotent for the same inode.
                current_row, authority = recovery_authorization_v2(
                    ledger=ledger, upload_id=upload_id, authorize=authorize_recovery,
                    operation="recover_finalize",
                )
                _assert_finalizing_binding(current_row, row)
                ledger.record_published_identity(
                    upload_id, {"device": final_identity[0], "inode": final_identity[1]},
                    digest, size, authority_context=authority,
                )
            # Do not treat a missing/unavailable parent as completed cleanup.
            # Only exact leaf ENOENT under this opened parent or durable unlink is accepted.
            with work.parent(sp, create=False) as src:
                current = _identity(src, sl)
                if current is not None:
                    if current != staging_identity:
                        raise V2HandleRecoveryError("staging identity changed after publication")
                    work.unlink_regular(src, sl, staging_identity)
                # Confirm staging-name absence is durable even when a previous
                # cleanup removed the leaf but failed before parent fsync.
                work.flush_directory(src)
        current_row, authority = recovery_authorization_v2(
            ledger=ledger, upload_id=upload_id, authorize=authorize_recovery,
            operation="recover_finalize",
        )
        _assert_finalizing_binding(current_row, row, final_identity=final_identity)
        ledger.complete_upload(
            upload_id, {"device": final_identity[0], "inode": final_identity[1]},
            digest, size, outcome="RECOVERED", authority_context=authority,
        )
        return {"upload_id": upload_id, "state": "COMPLETED", "recovered": True,
                "readback_verified": True, "bytes": size, "sha256": digest}
