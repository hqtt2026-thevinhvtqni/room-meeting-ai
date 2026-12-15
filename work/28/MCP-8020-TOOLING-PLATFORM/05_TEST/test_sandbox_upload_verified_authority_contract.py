"""Contract tests for immutable, expiring Core upload authority context."""
import dataclasses
import time

import pytest

from sandbox_upload_verified_authority_v1 import (
    VerifiedUploadAuthorityContext,
    VerifiedUploadAuthorityError,
)


def valid_tuple(**changes):
    value = {
        "grant_id": "G-1",
        "session_id": "S-1",
        "principal_id": "P-1",
        "canonical_work_id": "CW-1",
        "mapping_id": "M-1",
        "mapping_version": "1",
        "policy_version": "PV1",
        "revocation_epoch": 7,
        "expires_at": int(time.time()) + 600,
        "authority_expires_at": int(time.time()) + 30,
    }
    value.update(changes)
    return value


def test_core_result_is_converted_to_frozen_typed_context():
    context = VerifiedUploadAuthorityContext.from_core_result(valid_tuple())
    assert context.revocation_epoch == 7
    with pytest.raises(dataclasses.FrozenInstanceError):
        context.revocation_epoch = 8


def test_expired_authorization_response_is_rejected():
    with pytest.raises(VerifiedUploadAuthorityError, match="fresh Core authorization context has expired"):
        VerifiedUploadAuthorityContext.from_core_result(
            valid_tuple(authority_expires_at=int(time.time()) - 1)
        )


def test_expired_grant_can_be_reauthorized_for_recovery_with_fresh_core_decision():
    context = VerifiedUploadAuthorityContext.from_core_result(
        valid_tuple(expires_at=int(time.time()) - 1)
    )
    assert context.expires_at < int(time.time())
    assert context.authority_expires_at > int(time.time())


def test_partial_or_extra_authority_tuple_is_rejected():
    value = valid_tuple()
    value.pop("mapping_version")
    with pytest.raises(VerifiedUploadAuthorityError, match="complete authority tuple"):
        VerifiedUploadAuthorityContext.from_core_result(value)
    value = valid_tuple(extra="not-allowed")
    with pytest.raises(VerifiedUploadAuthorityError, match="complete authority tuple"):
        VerifiedUploadAuthorityContext.from_core_result(value)


def test_context_must_match_every_locked_ledger_field():
    context = VerifiedUploadAuthorityContext.from_core_result(valid_tuple())
    row = valid_tuple()
    context.assert_matches_ledger_row(row)
    row["revocation_epoch"] += 1
    with pytest.raises(VerifiedUploadAuthorityError, match="revocation_epoch"):
        context.assert_matches_ledger_row(row)
