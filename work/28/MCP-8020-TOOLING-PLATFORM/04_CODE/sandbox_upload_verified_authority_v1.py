"""Immutable handoff contract for fresh canonical-Core upload authorization.

The Core adapter is the trusted producer. Consumers compare the persisted grant
tuple against the locked ledger row and enforce a separate short-lived authorization
response expiry. This object is a typed transport contract, not a cryptographic signature.
"""
from __future__ import annotations

from dataclasses import dataclass
import time


class VerifiedUploadAuthorityError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class VerifiedUploadAuthorityContext:
    grant_id: str
    session_id: str
    principal_id: str
    canonical_work_id: str
    mapping_id: str
    mapping_version: str
    policy_version: str
    revocation_epoch: int
    expires_at: int
    authority_expires_at: int

    @classmethod
    def from_core_result(cls, value):
        if isinstance(value, cls):
            context = value
        elif isinstance(value, dict) and set(value) == {
            "grant_id", "session_id", "principal_id", "canonical_work_id",
            "mapping_id", "mapping_version", "policy_version",
            "revocation_epoch", "expires_at", "authority_expires_at",
        }:
            context = cls(**value)
        else:
            raise VerifiedUploadAuthorityError("Core authorization must return the complete authority tuple")
        for key in ("grant_id", "session_id", "principal_id", "canonical_work_id",
                    "mapping_id", "mapping_version", "policy_version"):
            value = getattr(context, key)
            if not isinstance(value, str) or not value:
                raise VerifiedUploadAuthorityError("invalid Core authority tuple")
        for key in ("revocation_epoch", "expires_at", "authority_expires_at"):
            value = getattr(context, key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise VerifiedUploadAuthorityError("invalid Core authority tuple")
        if context.authority_expires_at <= int(time.time()):
            raise VerifiedUploadAuthorityError("fresh Core authorization context has expired")
        return context

    def as_dict(self):
        return {
            "grant_id": self.grant_id,
            "session_id": self.session_id,
            "principal_id": self.principal_id,
            "canonical_work_id": self.canonical_work_id,
            "mapping_id": self.mapping_id,
            "mapping_version": self.mapping_version,
            "policy_version": self.policy_version,
            "revocation_epoch": self.revocation_epoch,
            "expires_at": self.expires_at,
        }

    def assert_matches_ledger_row(self, row):
        if not isinstance(row, dict):
            raise VerifiedUploadAuthorityError("locked ledger row is required")
        actual = self.as_dict()
        for key, expected in actual.items():
            if row.get(key) != expected:
                raise VerifiedUploadAuthorityError("Core authority tuple differs from locked ledger row: " + key)
        return self
