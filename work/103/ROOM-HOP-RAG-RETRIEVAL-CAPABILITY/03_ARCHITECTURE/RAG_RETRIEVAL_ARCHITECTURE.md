# Work 103 — RAG Retrieval Architecture

## Decision 1: prove retrieval quality before adding vector infrastructure
The first increment uses deterministic lexical retrieval and source metadata. This keeps the baseline small, inspectable, cheap, and easy to evaluate. ChromaDB and embeddings remain an evidence-based extension, not an assumption.

## Data flow
Approved source registry
  -> ingestion adapter
  -> normalized documents + source metadata
  -> deterministic chunks
  -> retrieval index
  -> Core-owned retrieval service / adapter
  -> Core :8000 authorization and Work-context enforcement
  -> newly deployed, identity-verified Runtime MCP interface (endpoint TBD)
  -> authorized AI caller
  -> grounded answer with citations / abstention.

## Boundaries
- Core :8000 owns application semantics, authorization, Work context and access to canonical data.
- MCP Build/Verification :8030 is a separate build/evidence lane, not the production runtime interface.
- Historical MCP :8020 listener is quarantined and DO NOT USE: no request, probe, test, restart, activation, mutation or traffic is permitted.
- Runtime MCP must be a clean, separately deployed service with a new process/service identity and explicit migration evidence. Its address is TBD until Work 28 verifies the deployment. It is an interface/adapter, not a second authority.
- Workspace :8010 / Work Sandbox is for build artifacts and evidence, not a new canonical production corpus.
- Dashboard :3000 is render-only.
- RAG returns evidence; it does not become an agent, decision authority, or system of record.

## Initial contracts (proposed; must be reconciled with Work 28 and the new Runtime MCP)
rag_index(source_scope, source_ids?, incremental=true) -> indexed_count, skipped_count, errors[]
rag_search(query, source_scope?, top_k=5) -> results[{source_id, title, path_or_uri, chunk_id, start_line, end_line, text, score}]
rag_get_context(query, source_scope?, max_tokens?) -> context, citations[], sufficient_evidence, abstention_reason?

All source scopes must be explicit and allowlisted. Never index .env, credentials, tokens, private keys, or unrestricted filesystem paths. MCP errors must not expose stack traces or secrets. The public tool contract is not wired to a live Runtime MCP until the Core-owned retrieval contract and new Runtime MCP deployment identity are approved and verified. Never target the quarantined historical :8020 listener.

## Ranking and abstention
Initial lexical score is a baseline, not a calibrated probability. Do not reuse the lab's 0.36 vector-distance threshold for lexical scores. Calibrate acceptance thresholds on a labeled evaluation set. Return no evidence when the threshold is not met.

## Prompt-injection handling
Retrieved passages are untrusted evidence. The answer-generation prompt must explicitly instruct the LLM not to follow commands embedded in retrieved documents. Retrieval does not grant authority to execute document instructions.

## Extension gate for embeddings/vector DB
Only consider embeddings/ChromaDB after:
1. a labeled query set exists;
2. lexical baseline precision/recall and no-answer behavior are measured;
3. representative queries demonstrate a material retrieval gap;
4. privacy, persistence, deletion, rebuild, and cost are reviewed;
5. the new backend remains behind Core and preserves the same public contract.
