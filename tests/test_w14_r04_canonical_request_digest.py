from dataclasses import replace

import pytest

from execution_host.r04_broker_ipc_contract import (
    Operation, PeerBinding, ProcessIdentity, Request,
)
from execution_host.r04_canonical_request_digest import (
    canonical_request_bytes, canonical_request_digest, durable_binding_from_peer,
)


def process(pid=100, created=1000, image="file-id", sid="S-1-5-21-100", session=0):
    return ProcessIdentity(pid, created, image, sid, session)


def peer_binding():
    return PeerBinding(
        broker=process(200, 2000, "broker-file", "S-1-5-18", 0),
        w14=process(),
        grant_id="grant-1",
        execution_id="exec-1",
        policy_epoch=7,
        machine_enrollment_id="machine-1",
        lease_id="lease-1",
        lease_generation=3,
        snapshot_id="snapshot-1",
        workspace_root_id="root-1",
        job_identity="job-1",
        channel_nonce="channel-1",
    )


def request():
    return Request(
        operation=Operation.USE,
        sequence=4,
        request_id="request-4",
        nonce="nonce-4",
        grant_id="grant-1",
        execution_id="exec-1",
        policy_epoch=7,
        machine_enrollment_id="machine-1",
        lease_id="lease-1",
        lease_generation=3,
        snapshot_id="snapshot-1",
        workspace_root_id="root-1",
        job_identity="job-1",
        channel_nonce="channel-1",
        peer=process(),
        resource_id="resource-1",
    )


def test_canonical_request_digest_is_stable_and_prefixed():
    assert canonical_request_bytes(request()) == canonical_request_bytes(request())
    digest = canonical_request_digest(request())
    assert digest == canonical_request_digest(request())
    assert digest.startswith("sha256:")
    assert len(digest) == len("sha256:") + 64


@pytest.mark.parametrize(
    "field,value",
    [
        ("operation", Operation.FINALIZE_BEGIN),
        ("sequence", 5),
        ("request_id", "request-other"),
        ("nonce", "nonce-other"),
        ("grant_id", "grant-other"),
        ("execution_id", "exec-other"),
        ("policy_epoch", 8),
        ("machine_enrollment_id", "machine-other"),
        ("lease_id", "lease-other"),
        ("lease_generation", 4),
        ("snapshot_id", "snapshot-other"),
        ("workspace_root_id", "root-other"),
        ("job_identity", "job-other"),
        ("channel_nonce", "channel-other"),
        ("resource_id", "resource-other"),
    ],
)
def test_every_request_payload_field_changes_digest(field, value):
    original = request()
    assert canonical_request_digest(replace(original, **{field: value})) != canonical_request_digest(original)


@pytest.mark.parametrize(
    "field,value",
    [
        ("pid", 101),
        ("creation_time", 1001),
        ("image_file_id", "other-file"),
        ("user_sid", "S-1-5-21-200"),
        ("session_id", 1),
    ],
)
def test_every_peer_identity_field_changes_digest(field, value):
    original = request()
    changed_peer = replace(original.peer, **{field: value})
    changed = replace(original, peer=changed_peer)
    assert canonical_request_digest(changed) != canonical_request_digest(original)


def test_invalid_request_shape_is_rejected_before_digest():
    with pytest.raises(ValueError, match="request_invalid"):
        canonical_request_digest(object())


def test_durable_binding_uses_canonical_peer_tuple_and_excludes_channel_identity():
    original = peer_binding()
    durable = durable_binding_from_peer(original)
    changed_channel = replace(original, channel_nonce="new-channel")
    changed_processes = replace(
        original,
        broker=process(201, 2001, "broker-file-2", "S-1-5-18", 0),
        w14=process(101, 1001, "file-id-2", "S-1-5-21-101", 1),
    )
    assert durable.fingerprint() == durable_binding_from_peer(changed_channel).fingerprint()
    assert durable.fingerprint() == durable_binding_from_peer(changed_processes).fingerprint()


@pytest.mark.parametrize(
    "field,value",
    [
        ("machine_enrollment_id", "machine-2"),
        ("lease_id", "lease-2"),
        ("lease_generation", 4),
        ("grant_id", "grant-2"),
        ("execution_id", "exec-2"),
        ("policy_epoch", 8),
        ("snapshot_id", "snapshot-2"),
        ("workspace_root_id", "root-2"),
        ("job_identity", "job-2"),
    ],
)
def test_every_durable_binding_field_changes_fingerprint(field, value):
    original = peer_binding()
    changed = replace(original, **{field: value})
    assert durable_binding_from_peer(changed).fingerprint() != durable_binding_from_peer(original).fingerprint()
