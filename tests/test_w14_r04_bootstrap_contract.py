from __future__ import annotations

import pytest

from execution_host.r04_bootstrap_contract import (
    REQUIRED_PROVIDER_ORDER,
    PreflightState,
    ProviderObservation,
    ProviderState,
    assess_contract_completeness,
)


def _all_available():
    return [
        ProviderObservation(provider_id, ProviderState.AVAILABLE)
        for provider_id in REQUIRED_PROVIDER_ORDER
    ]


def test_all_synthetic_provider_observations_are_only_complete_for_review():
    result = assess_contract_completeness(_all_available())

    assert result.state is PreflightState.COMPLETE_FOR_REVIEW
    assert result.blockers == ()
    assert result.observed_provider_ids == REQUIRED_PROVIDER_ORDER
    # The API has no trusted/verified/authorized state or capability field.
    assert not hasattr(result, "verified_machine_policy")
    assert not hasattr(result, "capability")


@pytest.mark.parametrize(
    ("state", "expected_prefix"),
    [
        (ProviderState.UNAVAILABLE, "unavailable:"),
        (ProviderState.STALE, "stale:"),
        (ProviderState.INVALID, "invalid:"),
        (ProviderState.MISMATCH, "mismatch:"),
        (ProviderState.UNKNOWN, "unknown:"),
    ],
)
def test_any_non_available_provider_blocks(state, expected_prefix):
    observations = _all_available()
    observations[5] = ProviderObservation(REQUIRED_PROVIDER_ORDER[5], state)

    result = assess_contract_completeness(observations)

    assert result.state is PreflightState.BLOCKED
    assert any(item.startswith(expected_prefix) for item in result.blockers)


def test_missing_provider_blocks():
    result = assess_contract_completeness(_all_available()[:-1])

    assert result.state is PreflightState.BLOCKED
    assert f"missing:{REQUIRED_PROVIDER_ORDER[-1]}" in result.blockers


def test_unknown_provider_blocks_even_when_required_set_is_present():
    observations = _all_available()
    observations.append(ProviderObservation("caller_selected_signer", ProviderState.AVAILABLE))

    result = assess_contract_completeness(observations)

    assert result.state is PreflightState.BLOCKED
    assert "unknown:caller_selected_signer" in result.blockers


def test_duplicate_provider_blocks():
    observations = _all_available()
    observations.append(observations[0])

    result = assess_contract_completeness(observations)

    assert result.state is PreflightState.BLOCKED
    assert f"duplicate:{REQUIRED_PROVIDER_ORDER[0]}" in result.blockers


def test_observation_must_be_typed():
    with pytest.raises(TypeError, match="bootstrap_observation_type_invalid"):
        assess_contract_completeness([{"provider_id": "trust_anchor", "state": "available"}])


def test_state_must_be_enum_not_caller_string():
    with pytest.raises(ValueError, match="bootstrap_provider_state_invalid"):
        assess_contract_completeness([
            ProviderObservation("trust_anchor", "available")  # type: ignore[arg-type]
        ])
