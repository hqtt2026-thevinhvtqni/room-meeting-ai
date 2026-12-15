"""Static safety contract for F02 BEGIN v3 + PREPARED recovery v4.

These tests are not execution evidence for filesystem/SQLite behavior. Runtime
fault-injection tests remain mandatory before integration.
"""
from pathlib import Path
import ast

ROOT = Path(__file__).parents[1] / "04_CODE"
BEGIN = ROOT / "sandbox_upload_handle_begin_v3_recovery_safe_candidate.py"
RECOVERY = ROOT / "sandbox_upload_handle_begin_intent_recovery_v4_candidate.py"


def _function(tree, name):
    return next(
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
    )


def test_begin_v3_reserves_before_filesystem_create_and_records_identity_before_commit():
    source = BEGIN.read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = _function(tree, "begin_handle_upload_intent_first_v3")
    calls = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else (
                node.func.id if isinstance(node.func, ast.Name) else ""
            )
            calls.append((name, node.lineno))
    reserve = min(line for name, line in calls if name == "reserve_begin_intent")
    create = min(line for name, line in calls if name == "create_exclusive")
    record = min(line for name, line in calls if name == "record_begin_staging_identity")
    commit = min(line for name, line in calls if name == "commit_begin_intent")
    assert reserve < create < record < commit
    assert '"grant_row", "authority_context"' in source
    assert "VerifiedUploadAuthorityContext.from_core_result" in source
    assert "authority_context=authority" in source


def test_begin_v3_exception_handlers_never_cleanup_or_terminalize_prepared_intent():
    source = BEGIN.read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = _function(tree, "begin_handle_upload_intent_first_v3")
    handlers = [node for node in ast.walk(fn) if isinstance(node, ast.ExceptHandler)]
    assert handlers
    for handler in handlers:
        calls = [
            node.func.attr if isinstance(node.func, ast.Attribute) else (
                node.func.id if isinstance(node.func, ast.Name) else ""
            )
            for node in ast.walk(handler) if isinstance(node, ast.Call)
        ]
        assert "abort_begin_intent" not in calls
        assert "unlink_regular" not in calls
    # created_identity is None is a valid ambiguity guard when reconciling a
    # possibly committed session; the invariant is that the exception handler
    # itself never unlinks or terminalizes the PREPARED intent.
    assert 'current.get("state") == "PREPARED"' in source


def test_recovery_v4_only_leaf_inspection_maps_enoent_to_absence():
    source = RECOVERY.read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = _function(tree, "_entry_identity")
    handlers = [node for node in ast.walk(fn) if isinstance(node, ast.ExceptHandler)]
    assert any(isinstance(h.type, ast.Name) and h.type.id == "FileNotFoundError" for h in handlers)
    recovery = _function(tree, "recover_prepared_begin_intent_v4")
    outer_handlers = [
        h for h in ast.walk(recovery)
        if isinstance(h, ast.ExceptHandler)
        and isinstance(h.type, ast.Name) and h.type.id == "FileNotFoundError"
    ]
    # The only two outer ENOENT catches classify failed context entry as
    # Work-unavailable or parent-unavailable; neither assigns actual=None.
    assert len(outer_handlers) == 2
    handler_text = "\\n".join(ast.unparse(h) for h in outer_handlers)
    assert "PreparedBeginWorkUnavailable" in handler_text
    assert "PreparedBeginParentUnavailable" in handler_text
    assert "actual = None" not in handler_text


def test_recovery_v4_authorizes_before_opening_work_and_establishes_parent():
    source = RECOVERY.read_text(encoding="utf-8")
    assert source.index('authorize_recovery(row, "recover_begin")') < source.index("adapter.work(")
    assert "work.parent(parent, create=True)" in source
    assert "os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)" in source
    assert "work.unlink_regular(parent_fd, leaf, recorded)" in source
    assert "work.flush_directory(parent_fd)" in source
    assert "VerifiedUploadAuthorityContext.from_core_result" in source
    assert "authority.assert_matches_ledger_row(row)" in source
    assert "authority_context=authority" in source
    assert 'authorize_recovery(row, "recover_begin") is not True' not in source


ABORT_RECOVERY = ROOT / "sandbox_upload_handle_abort_recovery_v3_store_candidate.py"


def test_begin_v3_uses_only_its_defined_exception_class():
    source = BEGIN.read_text(encoding="utf-8")
    assert "HandleBeginV2Error" not in source
    assert "class HandleBeginV3Error" in source
    tree = ast.parse(source)
    raised = [
        node.exc.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)
        and isinstance(node.exc.func, ast.Name)
    ]
    assert raised
    assert set(raised) == {"HandleBeginV3Error"}


def test_abort_and_finalize_recovery_do_not_swallow_parent_open_enoent():
    source = ABORT_RECOVERY.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for name in ("recover_aborting_handle_upload_v2", "recover_finalizing_handle_upload_v2"):
        fn = _function(tree, name)
        broad = [
            node for node in ast.walk(fn)
            if isinstance(node, ast.ExceptHandler)
            and isinstance(node.type, ast.Name)
            and node.type.id == "FileNotFoundError"
        ]
        assert not broad
    assert source.count("work.parent(sp, create=False)") >= 3
    assert "_identity(src, sl)" in source


def test_recovery_v4_rechecks_locked_row_matches_the_prelock_serialization_tuple():
    source = RECOVERY.read_text(encoding="utf-8")
    tree = ast.parse(source)
    recovery = _function(tree, "recover_prepared_begin_intent_v4")
    calls = [node for node in ast.walk(recovery)
             if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute)
             and node.func.attr == "lock_upload"]
    assert len(calls) == 1
    locked_read = source.index('row = ledger.get_intent(intent_id)', source.index('with PosixWorkHandle.lock_upload'))
    tuple_check = source.index('begin intent authority tuple changed before recovery lock')
    authorize = source.index('authorize_recovery(row, "recover_begin")')
    assert locked_read < tuple_check < authorize
    assert '("principal_id", "canonical_work_id", "idempotency_key")' in source
