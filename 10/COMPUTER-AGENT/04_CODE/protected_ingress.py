from __future__ import annotations

import hmac
import json
import os
import re
import sqlite3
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
                "SELECT nonce,claim_ref,request_sha256,state,response_json "
                "FROM protected_executions WHERE grant_id=? AND execution_id=?",
                (body["grant_id"], body["execution_id"]),
            ).fetchone()
        if row is None:
            return None
        if row[:3] != (body["nonce"], body["claim_ref"], body["request_sha256"]):
            return "CONFLICT", None
        response = json.loads(row[4]) if row[4] else None
        if row[3] == "COMPLETED" and response:
            return "COMPLETED", response
        return "IN_DOUBT", None

    def reserve(self, body: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT nonce,claim_ref,request_sha256,state,response_json "
                "FROM protected_executions WHERE grant_id=? AND execution_id=?",
                (body["grant_id"], body["execution_id"]),
            ).fetchone()
            if row:
                same = row[:3] == (body["nonce"], body["claim_ref"], body["request_sha256"])
                if not same:
                    db.execute("ROLLBACK")
                    return "CONFLICT", None
                state = row[3]
                response = json.loads(row[4]) if row[4] else None
                db.execute("COMMIT")
                if state == "COMPLETED" and response:
                    return "COMPLETED", response
                return "IN_DOUBT", None
            db.execute(
                "INSERT INTO protected_executions "
                "(grant_id,execution_id,nonce,claim_ref,request_sha256,state) "
                "VALUES (?,?,?,?,?,'RUNNING')",
                (body["grant_id"], body["execution_id"], body["nonce"],
                 body["claim_ref"], body["request_sha256"]),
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
        state, cached = self.ledger.reserve(body)
        return state, cached, {"body": body, "grant": grant, "operation": config["operation"],
                               "arguments": config["arguments"]} if state == "NEW" else None

    def finish(self, prepared: dict[str, Any], response: dict[str, Any]) -> None:
        self.ledger.finish(prepared["body"], response)
