# WP-CO05 — W10 Source Boundary Audit and Operation Contract Gap
Date: 2026-12-09
Scope: GitHub source read-only audit; no W10 source changes in this record.

## Exact source observations

Repository: `hqtt2026-thevinhvtqni/Computer-Agent`
- Branch `main`, `04_CODE/agent_api.py` blob: `44e16cf75af614b93146f86863beceaf445c35e6`.
- Branch `main`, `04_CODE/agent_runtime.py` blob: `e8153c180afc571efc5fe3e2b2afdee3afc88d13`.
- Branch `main`, `04_CODE/models.py` blob: `e6779ce86b0990cd7cbc795c99e016da347214fb`.
- Candidate branch `work/wp-co05-w10-adapter-contract-20261208` returns the same `agent_api.py` blob SHA as main. Therefore the W10 HTTP ingress implementation is unchanged in this candidate.

Observed API behavior in `04_CODE/agent_api.py`:
- Binds `ThreadingHTTPServer` to `127.0.0.1` on configured port (default 8787).
- Exposes `GET /health`.
- Exposes unauthenticated `POST /agent/execute`; parses caller-provided task/actions/verification and invokes `AgentRuntime(...).execute(...)`.
- Adds `Access-Control-Allow-Origin: *` and answers OPTIONS.
- No peer process identity, Windows token/SID inspection, Named Pipe server, W14 service authentication, or W10 durable ingress deduplication is visible in this source.
- No `/agent/host/execute` route is present in this exact file; absence in this file does not establish that no other listener or route exists elsewhere.

Observed action contract in `04_CODE/models.py`:
- Action enum: observe, navigate, click, type, key_press, scroll, wait, extract, screenshot, download, close.
- This is a browser/UI action vocabulary, not the typed file/process operation vocabulary used in the W14 candidate envelope test (e.g. `read_file`).
- The W10 runtime executes those actions through the Playwright browser adapter. It is not a W14 dispatch adapter and has no grant verification.

Candidate branch observation:
- Branch `work/wp-co05-w10-adapter-contract-20261208` exists in the Computer-Agent repository.
- Commit `78be589078c56d9f7d5b831498312f24f4f3f4c9` changes `05_TEST/test_w14_contract.py` to bind work_id, execution_id, purpose, policy_revision, source_sha256 and timeout_seconds into the request digest, and adds a timeout-mutation rejection test.
- This commit is a contract-test change. It does not modify `04_CODE/agent_api.py`, implement a Named Pipe server, authenticate a Windows peer, or integrate ProcessSupervisor/Job Object.
- The candidate test envelope's sample operation `read_file` does not match the current W10 browser Action enum. The protocol vocabularies are not yet reconciled.

## Findings

1. W10 HTTP execution endpoint is not acceptable as the protected W14 ingress. Loopback binding is not peer authentication.
2. Wildcard CORS is not authentication and does not prevent local processes from calling the endpoint.
3. Current candidate branch does not close this route; its API file is byte-identical by blob SHA to main.
4. W10's current Action model and W14 candidate operation envelope are semantically different. A raw translation layer would be unsafe and is not approved.
5. The exact source inspected does not prove the absence of other listeners, launchers, or local-only endpoints. A complete repository/runtime inventory remains required.
6. No W10 Windows service identity, authenticated IPC endpoint, durable ingress receipt, or Job Object-backed execution lifecycle is evidenced by the inspected files.

## Binding decision

Do not map Core Grant operations directly to arbitrary browser Action objects. Define a narrow, versioned capability contract first. Each approved operation must have:
- one stable operation identifier;
- a closed parameter schema with bounds and path/URL policy;
- explicit mapping to one W10-owned handler;
- an explicit side-effect classification;
- a bounded timeout and output/evidence contract;
- an authorization test showing that no other Action can be reached through the mapping.

The existing browser Action API may remain a separate Work 10 product surface, but it must not be treated as the protected Core→W14→W10 execution ingress.

## Required next work

A. Inventory all W10 HTTP servers, route tables, process launchers, adapters, and service startup scripts from the exact candidate branch and compare to local checkout without modifying it.

B. Select the first vertical slice operation based on actual Work 70 requirements, not by reusing the browser action list. Define one operation and its bounded schema.

C. Implement a separate W10 authenticated IPC server and W14 client. For Windows, authenticate the connected peer via OS token/SID; a pipe path/name or payload identity is insufficient.

D. Add ingress idempotency and durable receipt storage at W10. Bind receipt to execution_id, grant_id, canonical request digest, and runtime build identity.

E. Disable protected execution over HTTP. Preserve any independent Work 10 API only if its separate product contract requires it, but it must not share the protected authority path.

F. Add Windows tests for wrong peer SID, ordinary-user access denial, replay, digest mismatch, crash windows, Job Object descendant termination, and HTTP bypass attempts.

## Status

- Source readback: PASS for the three exact blobs listed above.
- Candidate branch HTTP ingress parity with main: CONFIRMED by identical `agent_api.py` blob SHA.
- W10 authenticated IPC: NOT IMPLEMENTED in inspected source.
- W10 HTTP bypass closure: NOT VERIFIED.
- W14 operation-to-W10 Action mapping: BLOCKED.
- Windows Job Object / restricted token / workspace lease: NOT VERIFIED.
- Core→W14→W10 runtime: NOT RUN.
- Release / execution gate: CLOSED.

This is an evidence and contract-gap record only. No W10 source was modified, no local checkout was touched, and no deployment or service action was performed.
