from __future__ import annotations

import ctypes
import os

import pytest

from execution_host.windows_handle_namespace import (
    HandleRelativeNamespaceError,
    _IO_STATUS_BLOCK,
    _OBJECT_ATTRIBUTES,
    _UNICODE_STRING,
    create_directory_relative,
    validate_relative_directory_name,
)


@pytest.mark.parametrize("name", ["snapshot-001", "output_cache", "lease.v1"])
def test_accepts_single_relative_directory_component(name):
    assert validate_relative_directory_name(name) == name


@pytest.mark.parametrize(
    "name",
    ["", ".", "..", "../escape", "nested/child", r"..\\escape", "C:escape",
     "name:", "trailing.", "trailing ", "a" * 256, "bad\x00name"],
)
def test_rejects_non_component_or_ambiguous_relative_name(name):
    with pytest.raises(HandleRelativeNamespaceError, match="relative_child_name_invalid"):
        validate_relative_directory_name(name)


def test_native_structures_have_pointer_aligned_io_status_block():
    assert ctypes.sizeof(_UNICODE_STRING) in (8, 16)
    assert ctypes.sizeof(_OBJECT_ATTRIBUTES) in (24, 48)
    assert ctypes.sizeof(_IO_STATUS_BLOCK) == 2 * ctypes.sizeof(ctypes.c_void_p)


def test_handle_relative_create_fails_closed_off_windows():
    if os.name == "nt":
        pytest.skip("native Windows handle acceptance is required")
    with pytest.raises(HandleRelativeNamespaceError, match="windows_only"):
        create_directory_relative(
            1, "snapshot-001", security_descriptor=ctypes.c_void_p(1),
            expected_sddl="O:SYD:P(A;;FA;;;SY)",
        )
