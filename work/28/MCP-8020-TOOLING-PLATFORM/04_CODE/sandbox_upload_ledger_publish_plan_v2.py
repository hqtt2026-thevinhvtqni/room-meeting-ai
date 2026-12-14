"""Build a fresh, fail-closed F02 PublishPlan from the V2 SQLite ledger.

The caller supplies authorize_row(row), which MUST reauthorize the current Core
grant and revocation epoch and validate the grant against this exact row. This
factory is invoked by the bridge resolver while the stable upload lock is held.
"""
from __future__ import annotations

from sandbox_upload_ledger_v2_migration import validate_v2_location
from sandbox_upload_durable_publish_adapter_v1 import PublishPlan


class LedgerPublishPlanError(RuntimeError):
    pass


def make_publish_plan(*, ledger, upload_id: str, authorize_row) -> PublishPlan:
    row = ledger.get(upload_id)
    if not row:
        raise LedgerPublishPlanError("upload session not found")
    if row.get("state") != "UPLOADING":
        raise LedgerPublishPlanError("only UPLOADING rows may enter finalize")
    if (row.get("received_bytes") != row.get("expected_bytes")
            or row.get("next_index") != row.get("chunk_count")):
        raise LedgerPublishPlanError("upload byte coverage is incomplete")

    staging_parent, staging_leaf, destination_parent, destination_leaf, identity = (
        validate_v2_location(row)
    )
    authorize_row(row)  # fresh Core grant/revocation validation under bridge lock

    expected_digest = row.get("expected_sha256")
    expected_bytes = row.get("expected_bytes")
    if (not isinstance(expected_digest, str) or len(expected_digest) != 64
            or any(c not in "0123456789abcdef" for c in expected_digest)):
        raise LedgerPublishPlanError("invalid expected digest in ledger")
    if isinstance(expected_bytes, bool) or not isinstance(expected_bytes, int) or expected_bytes < 0:
        raise LedgerPublishPlanError("invalid expected byte count in ledger")

    def persist_finalizing() -> None:
        current = ledger.get(upload_id)
        if not current or current.get("state") != "UPLOADING":
            raise LedgerPublishPlanError("ledger state changed before FINALIZING")
        ledger.transition(
            upload_id, "UPLOADING", "FINALIZING", "FINALIZE_STARTED",
            expected_digest,
        )

    def persist_completed(final_identity, digest, size) -> None:
        # Atomic state + final identity + audit + quota release. A separate
        # update after transition would leave a non-atomic receipt and is forbidden.
        with ledger.lock, ledger.db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                "SELECT * FROM sessions WHERE upload_id=?", (upload_id,)
            ).fetchone()
            if not current:
                connection.rollback()
                raise LedgerPublishPlanError("upload row disappeared")
            if current["state"] != "FINALIZING":
                connection.rollback()
                raise LedgerPublishPlanError("ledger state is not FINALIZING")
            if (size != current["expected_bytes"]
                    or digest != current["expected_sha256"]):
                connection.rollback()
                raise LedgerPublishPlanError("verified publication differs from ledger")
            device, inode = final_identity
            if (isinstance(device, bool) or not isinstance(device, int) or device < 0
                    or isinstance(inode, bool) or not isinstance(inode, int) or inode <= 0):
                connection.rollback()
                raise LedgerPublishPlanError("invalid published object identity")
            changed = connection.execute(
                "UPDATE sessions SET state='COMPLETED',completed_sha256=?,"
                "final_device=?,final_inode=? WHERE upload_id=? AND state='FINALIZING'",
                (digest, device, inode, upload_id),
            ).rowcount
            if changed != 1:
                connection.rollback()
                raise LedgerPublishPlanError("FINALIZING transition did not affect exactly one row")
            ledger.audit(
                connection, "COMPLETED", dict(current), "PASS",
                current["received_bytes"], digest,
            )
            released = connection.execute(
                "UPDATE quota SET reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-1 "
                "WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=1",
                (current["expected_bytes"], current["canonical_work_id"],
                 current["expected_bytes"]),
            ).rowcount
            if released != 1:
                connection.rollback()
                raise LedgerPublishPlanError("quota reservation missing or inconsistent; refusing COMPLETED")
            connection.commit()

    return PublishPlan(
        work_id=row["sandbox_work_id"],
        staging_relative=f"{staging_parent}/{staging_leaf}" if staging_parent != "." else staging_leaf,
        destination_relative=f"{destination_parent}/{destination_leaf}" if destination_parent != "." else destination_leaf,
        staging_identity=identity,
        expected_sha256=expected_digest,
        expected_bytes=expected_bytes,
        persist_finalizing=persist_finalizing,
        persist_completed=persist_completed,
    )
