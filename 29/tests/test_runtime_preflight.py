import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import preflight_runtime


@pytest.mark.parametrize(
    ("git_output", "expected"),
    [
        ("0 182", (182, 0)),
        ("0\\t182\\n", (182, 0)),
        ("7 182", (182, 7)),
        ("182 0", (0, 182)),
    ],
)
def test_parse_ahead_behind_uses_git_left_right_order(git_output, expected):
    assert preflight_runtime._parse_ahead_behind(git_output) == expected


@pytest.mark.parametrize("git_output", ["", "1", "x 2", "1 2 3", "-1 2"])
def test_parse_ahead_behind_rejects_malformed_counts(git_output):
    assert preflight_runtime._parse_ahead_behind(git_output) is None
