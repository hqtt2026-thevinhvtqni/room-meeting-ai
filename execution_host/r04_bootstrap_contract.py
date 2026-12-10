"""Non-authoritative R-04 bootstrap contract-completeness classifier.

This module performs no I/O, cryptography, OS identity lookup, time lookup,
filesystem access, token operation, key operation, or capability issuance.
A COMPLETE_FOR_REVIEW result is not a trusted policy and never authorizes work.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class ProviderState(str, Enum):
    """Evidence status supplied to a documentation/test-only classifier."""

    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    STALE = "stale"
    INVALID = "invalid"
    MISMATCH = "mismatch"
    UNKNOWN = "unknown"


class PreflightState(str, Enum):
    BLOCKED = "blocked"
    COMPLETE_FOR_REVIEW = "complete_for_review_not_authority"


# Ordering is normative for the conceptual design. This list does not invoke
# providers and must not be treated as a production verification pipeline.
REQUIRED_PROVIDER_ORDER: tuple[str, ...] = (
    "machine_enrollment",
    "protected_bootstrap_root",
    "pinned_policy_reader",
    "trust_anchor",
    "signature_verifier",
    "trusted_time",
    "protected_state",
    "revocation",
    "os_identity",
    "pinned_resource_verifier",
    "capability_issuer_review_only",
)


@dataclass(frozen=True)
class ProviderObservation:
    """A synthetic observation; its contents are not authenticated."""

    provider_id: str
    state: ProviderState


@dataclass(frozen=True)
class PreflightAssessment:
    """Completeness result only; intentionally contains no trust capability."""

    state: PreflightState
    blockers: tuple[str, ...]
    observed_provider_ids: tuple[str, ...]


def assess_contract_completeness(
    observations: Iterable[ProviderObservation],
) -> PreflightAssessment:
    """Classify whether every conceptual provider has a positive observation.

    This pure function is safe for deterministic contract tests only. Even
    when every synthetic observation is AVAILABLE, it returns
    COMPLETE_FOR_REVIEW_NOT_AUTHORITY. It does not verify the observations.
    """
    seen: dict[str, ProviderState] = {}
    duplicates: set[str] = set()
    unknown: set[str] = set()

    for item in observations:
        if not isinstance(item, ProviderObservation):
            raise TypeError("bootstrap_observation_type_invalid")
        if not isinstance(item.provider_id, str) or not item.provider_id:
            raise ValueError("bootstrap_provider_id_invalid")
        if not isinstance(item.state, ProviderState):
            raise ValueError("bootstrap_provider_state_invalid")
        if item.provider_id in seen:
            duplicates.add(item.provider_id)
        else:
            seen[item.provider_id] = item.state
        if item.provider_id not in REQUIRED_PROVIDER_ORDER:
            unknown.add(item.provider_id)

    blockers: list[str] = []
    for provider_id in REQUIRED_PROVIDER_ORDER:
        state = seen.get(provider_id)
        if state is None:
            blockers.append(f"missing:{provider_id}")
        elif state is not ProviderState.AVAILABLE:
            blockers.append(f"{state.value}:{provider_id}")

    blockers.extend(f"duplicate:{item}" for item in sorted(duplicates))
    blockers.extend(f"unknown:{item}" for item in sorted(unknown))

    return PreflightAssessment(
        state=(
            PreflightState.BLOCKED
            if blockers
            else PreflightState.COMPLETE_FOR_REVIEW
        ),
        blockers=tuple(blockers),
        observed_provider_ids=tuple(
            provider_id for provider_id in REQUIRED_PROVIDER_ORDER
            if provider_id in seen
        ),
    )
