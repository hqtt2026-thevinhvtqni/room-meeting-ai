from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sqlite3
import stat
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse


class ProtectedIngressError(RuntimeError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def workspace_source_sha256(root: str | Path, *, max_file_bytes: int = 256 * 1024 * 1024) -> str:
    """W10-side reproduction of Core's canonical workspace source digest."""
    base = Path(root)
    try:
        base_stat = base.lstat()
    except OSError as exc:
        raise ProtectedIngressError("w10_workspace_unreadable") from exc
    if stat.S_ISLNK(base_stat.st_mode) or not stat.S_ISDIR(base_stat.st_mode):
        raise ProtectedIngressError("w10_workspace_root_not_plain_directory")
    if getattr(base_stat, "st_file_attributes", 0) & 0x400:
        raise ProtectedIngressError("w10_workspace_root_reparse_point")
    base = base.resolve(strict=True)
    digest = __import__("hashlib").sha256()
    files = []
    directory_snapshot = {}
    windows_names = {}
    def walk_error(_error):
        raise ProtectedIngressError("w10_workspace_directory_unreadable")
    for current, dirs, names in os.walk(base, topdown=True, onerror=walk_error, followlinks=False):
        current_path = Path(current)
        try:
            current_info = current_path.stat()
        except OSError as exc:
            raise ProtectedIngressError("w10_workspace_directory_unreadable") from exc
        directory_snapshot[current_path] = (
            current_info.st_dev, current_info.st_ino, current_info.st_mtime_ns
        )
        kept_dirs = []
        for name in sorted(dirs):
            child = current_path / name
            try:
                info = child.lstat()
            except OSError as exc:
                raise ProtectedIngressError("w10_workspace_entry_unreadable") from exc
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ProtectedIngressError("w10_workspace_link_or_reparse_point")
            if not stat.S_ISDIR(info.st_mode):
                raise ProtectedIngressError("w10_workspace_non_directory_entry")
            if name not in _EXCLUDED_DIRS:
                kept_dirs.append(name)
        dirs[:] = kept_dirs
        for name in sorted(names):
            child = current_path / name
            try:
                info = child.lstat()
            except OSError as exc:
                raise ProtectedIngressError("w10_workspace_entry_unreadable") from exc
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ProtectedIngressError("w10_workspace_link_or_reparse_point")
            if not stat.S_ISREG(info.st_mode):
                raise ProtectedIngressError("w10_workspace_non_regular_file")
            component = unicodedata.normalize("NFC", name).rstrip(" .").casefold()
            stem = component.split(".", 1)[0].upper()
            if (not component or name.endswith((" ", ".")) or stem in {"CON", "PRN", "AUX", "NUL"}
                    or (len(stem) == 4 and stem[:3] in {"COM", "LPT"} and stem[3] in "123456789")):
                raise ProtectedIngressError("w10_workspace_windows_ambiguous_name")
            relative_name = child.relative_to(base).as_posix()
            relative_key = unicodedata.normalize("NFC", relative_name).casefold()
            previous = windows_names.get(relative_key)
            if previous is not None and previous != relative_name:
                raise ProtectedIngressError("w10_workspace_case_or_unicode_collision")
            windows_names[relative_key] = relative_name
            if info.st_size > max_file_bytes:
                raise ProtectedIngressError("w10_workspace_file_too_large")
            files.append(child)
    for path in sorted(files, key=lambda p: p.relative_to(base).as_posix().encode("utf-8")):
        relative = path.relative_to(base).as_posix().encode("utf-8")
        try:
            before = path.lstat()
            if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
                raise ProtectedIngressError("w10_workspace_file_type_changed")
            if getattr(before, "st_file_attributes", 0) & 0x400:
                raise ProtectedIngressError("w10_workspace_link_or_reparse_point")
            with path.open("rb") as stream:
                opened = os.fstat(stream.fileno())
                data = stream.read(max_file_bytes + 1)
                after_handle = os.fstat(stream.fileno())
            after = path.lstat()
        except OSError as exc:
            raise ProtectedIngressError("w10_workspace_file_unreadable") from exc
        if len(data) > max_file_bytes:
            raise ProtectedIngressError("w10_workspace_file_too_large")
        if (before.st_dev != opened.st_dev or before.st_ino != opened.st_ino
                or opened.st_dev != after_handle.st_dev or opened.st_ino != after_handle.st_ino
                or before.st_size != after_handle.st_size
                or before.st_mtime_ns != after_handle.st_mtime_ns
                or after.st_dev != after_handle.st_dev or after.st_ino != after_handle.st_ino
                or len(data) != after_handle.st_size):
            raise ProtectedIngressError("w10_workspace_changed_during_digest")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(str(len(data)).encode("ascii"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    for directory, expected in directory_snapshot.items():
        try:
            current = directory.stat()
        except OSError as exc:
            raise ProtectedIngressError("w10_workspace_directory_changed_during_digest") from exc
        if (current.st_dev, current.st_ino, current.st_mtime_ns) != expected:
            raise ProtectedIngressError("w10_workspace_directory_changed_during_digest")
    return digest.hexdigest()


class CoreClaimVerifier:
    """W10 independently verifies the bearer Grant and durable Core Claim."""

    def __init__(self, core_url: str, *, timeout: float = 5.0, transport=None):
        parsed = urlparse(core_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("core_authority_url_not_configured")
        if parsed.scheme != "https" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("remote_core_authority_requires_https")
        self.base_url = core_url.rstrip("/")
        self.timeout = float(timeout)
        self.transport = transport or self._http

    @staticmethod
    def _http(url: str, token: str, timeout: float) -> dict[str, Any]:
        req = urllib.request.Request(
            url, headers={"Authorization": "Bearer " + token, "Accept": "application/json"}
        )
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(req, timeout=timeout) as response:
                raw = response.read(65536)
        except urllib.error.HTTPError as exc:
            raise ProtectedIngressError("core_authority_rejected:" + str(exc.code)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ProtectedIngressError("core_authority_unreachable:" + type(exc).__name__) from None
        try:
            value = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeError):
            raise ProtectedIngressError("core_authority_invalid_json") from None
        if not isinstance(value, dict):
            raise ProtectedIngressError("core_authority_invalid_response")
        return value

    def verify(self, body: dict[str, Any]) -> dict[str, Any]:
        work_id = body["work_id"]
        grant_id = body["grant_id"]
        token = body["grant_token"]
        prefix = f"/works/{quote(work_id, safe='')}/execution-grants/{quote(grant_id, safe='')}"
        grant = self.transport(self.base_url + prefix + "/validate", token, self.timeout)
        expected_grant = {
            "work_id": work_id, "grant_id": grant_id,
            "purpose": "room_hop_execute", "operation": body["operation"],
            "status": "active", "source_sha256": body["source_sha256"],
            "policy_revision": body["policy_revision"],
        }
        for key, expected in expected_grant.items():
            if grant.get(key) != expected:
                raise ProtectedIngressError("core_grant_binding_mismatch:" + key)
        if not isinstance(grant.get("max_timeout_seconds"), int):
            raise ProtectedIngressError("core_grant_timeout_invalid")
        workspace = grant.get("execution_workspace")
        if not isinstance(workspace, str) or not workspace:
            raise ProtectedIngressError("core_execution_workspace_missing")
        actual_source = workspace_source_sha256(workspace)
        if not hmac.compare_digest(actual_source, body["source_sha256"]):
            raise ProtectedIngressError("w10_workspace_source_digest_mismatch")
        if body["timeout_seconds"] > grant["max_timeout_seconds"]:
            raise ProtectedIngressError("grant_timeout_exceeded")
        claim = self.transport(
            self.base_url + prefix + "/claims/" + quote(body["execution_id"], safe=""),
            token, self.timeout,
        )
        expected_claim = {
            "grant_id": grant_id, "execution_id": body["execution_id"],
            "nonce": body["nonce"], "claim_ref": body["claim_ref"],
            "request_sha256": body["request_sha256"],
            "state": "DISPATCH_COMMITTED",
        }
        for key, expected in expected_claim.items():
            if claim.get(key) != expected:
                raise ProtectedIngressError("core_claim_binding_mismatch:" + key)
        if claim.get("source_sha256") not in (None, body["source_sha256"]):
            raise ProtectedIngressError("core_claim_source_mismatch")
        if claim.get("policy_revision") not in (None, body["policy_revision"]):
            raise ProtectedIngressError("core_claim_policy_mismatch")
        return grant


class DurableW10ExecutionLedger:
    """SQLite at-most-once dispatch ledger. RUNNING is never auto-retried."""

    def __init__(self, path: str):
        if not isinstance(path, str) or not path.strip():
            raise ValueError("w10_execution_ledger_path_required")
        self.path = str(Path(path).expanduser().resolve())
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""
                CREATE TABLE IF NOT EXISTS protected_executions (
                    grant_id TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    work_id TEXT NOT NULL,
                    grant_token_sha256 TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    source_sha256 TEXT NOT NULL,
                    policy_revision TEXT NOT NULL,
                    timeout_seconds INTEGER NOT NULL,
                    nonce TEXT NOT NULL,
                    claim_ref TEXT NOT NULL,
                    request_sha256 TEXT NOT NULL,
                    state TEXT NOT NULL,
                    response_json TEXT,
                    PRIMARY KEY (grant_id, execution_id)
                )
            """)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5.0, isolation_level=None)
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def lookup(self, body: dict[str, Any]) -> tuple[str, dict[str, Any] | None] | None:
        """Read an exact prior reservation before online Grant validation.

        Completed results remain replay-readable after Grant expiry/revocation;
        nonterminal reservations remain IN_DOUBT and are never redispatched.
        """
        with self._connect() as db:
            row = db.execute(
                "SELECT work_id,grant_token_sha256,operation,source_sha256,policy_revision,timeout_seconds,"
                "nonce,claim_ref,request_sha256,state,response_json "
                "FROM protected_executions WHERE grant_id=? AND execution_id=?",
                (body["grant_id"], body["execution_id"]),
            ).fetchone()
        if row is None:
            return None
        expected = (
            body["work_id"], hashlib.sha256(body["grant_token"].encode("utf-8")).hexdigest(),
            body["operation"], body["source_sha256"], body["policy_revision"],
            body["timeout_seconds"], body["nonce"], body["claim_ref"], body["request_sha256"],
        )
        if row[:9] != expected:
            return "CONFLICT", None
        response = json.loads(row[10]) if row[10] else None
        if row[9] == "COMPLETED" and response:
            return "COMPLETED", response
        return "IN_DOUBT", None

    def reserve(self, body: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT work_id,grant_token_sha256,operation,source_sha256,policy_revision,timeout_seconds,"
                "nonce,claim_ref,request_sha256,state,response_json "
                "FROM protected_executions WHERE grant_id=? AND execution_id=?",
                (body["grant_id"], body["execution_id"]),
            ).fetchone()
            if row:
                same = row[:9] == (
                    body["work_id"], hashlib.sha256(body["grant_token"].encode("utf-8")).hexdigest(),
                    body["operation"], body["source_sha256"], body["policy_revision"],
                    body["timeout_seconds"], body["nonce"], body["claim_ref"], body["request_sha256"],
                )
                if not same:
                    db.execute("ROLLBACK")
                    return "CONFLICT", None
                state = row[9]
                response = json.loads(row[10]) if row[10] else None
                db.execute("COMMIT")
                if state == "COMPLETED" and response:
                    return "COMPLETED", response
                return "IN_DOUBT", None
            db.execute(
                "INSERT INTO protected_executions "
                "(grant_id,execution_id,work_id,grant_token_sha256,operation,source_sha256,policy_revision,"
                "timeout_seconds,nonce,claim_ref,request_sha256,state) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,'RUNNING')",
                (body["grant_id"], body["execution_id"], body["work_id"],
                 hashlib.sha256(body["grant_token"].encode("utf-8")).hexdigest(),
                 body["operation"], body["source_sha256"], body["policy_revision"],
                 body["timeout_seconds"], body["nonce"], body["claim_ref"],
                 body["request_sha256"]),
            )
            db.execute("COMMIT")
            return "NEW", None

    def finish(self, body: dict[str, Any], response: dict[str, Any]) -> None:
        state = "COMPLETED" if response.get("status") in {
            "PASS", "FAILED", "BLOCKED", "TIMEOUT", "DENIED", "CANCELLED"
        } else "IN_DOUBT"
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            cur = db.execute(
                "UPDATE protected_executions SET state=?,response_json=? "
                "WHERE grant_id=? AND execution_id=? AND nonce=? AND claim_ref=? "
                "AND request_sha256=? AND state='RUNNING'",
                (state, json.dumps(response, sort_keys=True, separators=(",", ":")),
                 body["grant_id"], body["execution_id"], body["nonce"],
                 body["claim_ref"], body["request_sha256"]),
            )
            if cur.rowcount != 1:
                db.execute("ROLLBACK")
                raise ProtectedIngressError("w10_execution_ledger_state_conflict")
            db.execute("COMMIT")


class W10ProtectedIngress:
    def __init__(self, *, core_url: str | None = None, credential: str | None = None,
                 ledger_path: str | None = None, registry: dict | None = None,
                 verifier=None, ledger=None):
        self.credential = credential if credential is not None else os.getenv("COMPUTER_AGENT_W14_CREDENTIAL", "")
        if not isinstance(self.credential, str) or len(self.credential) < 32:
            raise ValueError("w10_w14_service_credential_not_configured")
        self.verifier = verifier or CoreClaimVerifier(
            core_url or os.getenv("ROOM_HOP_CORE_AUTHORITY_URL", "")
        )
        if registry is None:
            raw = os.getenv("COMPUTER_AGENT_W14_OPERATION_REGISTRY", "")
            try:
                registry = json.loads(raw) if raw else {}
            except ValueError:
                registry = {}
        if not isinstance(registry, dict):
            raise ValueError("w10_operation_registry_invalid")
        safe_registry = {}
        for key, value in registry.items():
            if (isinstance(key, str) and key and isinstance(value, dict)
                    and value.get("operation") == "run_pytest"
                    and isinstance(value.get("arguments"), dict)
                    and isinstance(value["arguments"].get("paths"), list)
                    and value["arguments"]["paths"]
                    and all(isinstance(p, str) and p and not p.startswith("-") for p in value["arguments"]["paths"])
                    and set(value["arguments"]).issubset({"paths", "cwd"})
                    and (value["arguments"].get("cwd") is None or isinstance(value["arguments"]["cwd"], str))):
                safe_registry[key] = {"operation": "run_pytest", "arguments": dict(value["arguments"])}
        self.registry = safe_registry
        self.ledger = ledger or DurableW10ExecutionLedger(
            ledger_path or os.getenv("COMPUTER_AGENT_W14_LEDGER_PATH", "")
        )

    @staticmethod
    def _validate_body(body: Any) -> dict[str, Any]:
        required = {
            "schema_version", "work_id", "grant_id", "grant_token", "execution_id",
            "nonce", "claim_ref", "request_sha256", "source_sha256",
            "policy_revision", "operation", "timeout_seconds",
        }
        if not isinstance(body, dict) or set(body) != required or body.get("schema_version") != 1:
            raise ProtectedIngressError("invalid_protected_execution_envelope")
        for key in required - {"schema_version", "timeout_seconds"}:
            if not isinstance(body.get(key), str) or not body[key]:
                raise ProtectedIngressError("invalid_protected_execution_field:" + key)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", body["execution_id"]):
            raise ProtectedIngressError("invalid_execution_id")
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", body["nonce"]):
            raise ProtectedIngressError("invalid_execution_nonce")
        for key in ("request_sha256", "source_sha256", "policy_revision"):
            if not re.fullmatch(r"[0-9a-f]{64}", body[key]):
                raise ProtectedIngressError("invalid_" + key)
        if (not isinstance(body["timeout_seconds"], int) or isinstance(body["timeout_seconds"], bool)
                or not 1 <= body["timeout_seconds"] <= 3600):
            raise ProtectedIngressError("invalid_timeout_seconds")
        return body

    @staticmethod
    def _workspace_bound_arguments(grant: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        raw_workspace = grant.get("execution_workspace")
        if not isinstance(raw_workspace, str) or not raw_workspace:
            raise ProtectedIngressError("w10_core_execution_workspace_missing")
        try:
            workspace = Path(raw_workspace).expanduser().resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            raise ProtectedIngressError("w10_core_execution_workspace_unavailable") from None
        if not workspace.is_dir():
            raise ProtectedIngressError("w10_core_execution_workspace_not_directory")

        raw_arguments = config.get("arguments")
        if not isinstance(raw_arguments, dict):
            raise ProtectedIngressError("w10_operation_arguments_invalid")
        raw_cwd = raw_arguments.get("cwd")
        try:
            cwd_candidate = Path(raw_cwd).expanduser() if raw_cwd is not None else workspace
            if not cwd_candidate.is_absolute():
                cwd_candidate = workspace / cwd_candidate
            cwd = cwd_candidate.resolve(strict=True)
        except (OSError, RuntimeError, TypeError, ValueError):
            raise ProtectedIngressError("w10_operation_cwd_unavailable") from None
        if not cwd.is_dir() or not cwd.is_relative_to(workspace):
            raise ProtectedIngressError("w10_operation_cwd_outside_core_workspace")

        raw_paths = raw_arguments.get("paths")
        if not isinstance(raw_paths, list) or not raw_paths:
            raise ProtectedIngressError("w10_operation_paths_invalid")
        paths = []
        for raw_path in raw_paths:
            if not isinstance(raw_path, str) or not raw_path or raw_path.startswith("-"):
                raise ProtectedIngressError("w10_operation_path_invalid")
            try:
                candidate = Path(raw_path).expanduser()
                if not candidate.is_absolute():
                    candidate = cwd / candidate
                resolved = candidate.resolve(strict=True)
            except (OSError, RuntimeError, TypeError, ValueError):
                raise ProtectedIngressError("w10_operation_path_unavailable") from None
            if not resolved.is_relative_to(cwd) or not (resolved.is_file() or resolved.is_dir()):
                raise ProtectedIngressError("w10_operation_path_outside_core_workspace")
            paths.append(str(resolved))
        return {"cwd": str(cwd), "paths": paths}

    def prepare(self, body: Any, supplied_credential: str) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None]:
        if not isinstance(supplied_credential, str) or not hmac.compare_digest(
            supplied_credential, self.credential
        ):
            raise PermissionError("w14_service_authentication_failed")
        body = self._validate_body(body)
        config = self.registry.get(body["operation"])
        if not config:
            raise PermissionError("w10_operation_not_configured")
        prior = self.ledger.lookup(body)
        if prior is not None:
            return prior[0], prior[1], None
        grant = self.verifier.verify(body)
        arguments = self._workspace_bound_arguments(grant, config)
        state, cached = self.ledger.reserve(body)
        return state, cached, {"body": body, "grant": grant, "operation": config["operation"],
                               "arguments": arguments} if state == "NEW" else None

    def finish(self, prepared: dict[str, Any], response: dict[str, Any]) -> None:
        self.ledger.finish(prepared["body"], response)
