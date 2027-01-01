# W78 — ROOM-HOP Tender AI

**Work ID:** W78  
**Product:** ROOM-HOP Tender AI  
**Status:** INITIATED — Git bootstrap only; implementation and Sandbox registration are pending.

## Purpose

Build a professional AI-assisted platform for Vietnamese public procurement (đấu thầu), supporting both procuring entities/investors and bidders through grounded legal intelligence, tender operations, and explainable evaluation support.

## Product principles

- Evidence first: every material legal or dossier conclusion must be traceable to source documents and applicable legal provisions.
- Human authority remains in control: the system supports analysis and workflow; it does not replace decisions of competent persons.
- Strict tenant/workspace separation: procuring-entity information, bidder information, and their respective tender dossiers must not leak across parties or workspaces.
- Auditability: preserve provenance, document versions, actions, review history, and decision rationale.
- Legal currency: distinguish effective law, amended/replaced provisions, effective dates, and source confidence. Never present stale or unverified law as current.
- No fabricated facts, citations, eligibility findings, or evaluation outcomes.

## Product pillars

1. **Legal Intelligence** — curated and versioned Vietnamese procurement legal knowledge, source-linked answers, effective-date awareness.
2. **Tender Operations** — dossier ingestion, extraction, checklisting, workflow support, and document quality review.
3. **AI Evaluation Support** — criteria mapping, evidence comparison, omission/risk detection, and explainable analysis for human reviewers.

## User domains

- **Procuring entity / investor / procuring organization:** planning, preparation and review of bidding documents, procurement execution, evaluation support, appraisal support, award and contract administration.
- **Bidder:** opportunity analysis, bidding-document review, bid preparation support, capacity/experience evidence mapping, compliance checks, and risk/omission detection.

The two domains may use shared public legal knowledge and common platform capabilities, but private data, dossiers, permissions, and activity records must remain isolated.

## Governance

- Product value, scope, and final acceptance: Vinh.
- Architecture and coordination: Xu, under delegated authority.
- Build and technical validation: assigned implementation agents, with evidence-based reporting.
- No autonomous award, rejection, approval, or other legally consequential decision.

## Repository layout

- `78/README.md` — Work entry point.
- `78/docs/SCOPE.md` — initial product scope and boundaries.
- Additional specifications, architecture, tests, and evidence will be added as they are defined and verified.

## Runtime / Sandbox registration

Sandbox registration is intentionally deferred. The following fields remain unset until the ROOM-HOP Sandbox is available and confirms the accepted identity:

- `sandbox_work_id`: pending (target: `W78`)
- `sandbox_identity_id`: pending
- `sandbox_registration_status`: BLOCKED — Sandbox connection unavailable at bootstrap

Do not infer successful Sandbox registration from the existence of this Git branch.

## Current stage

Git bootstrap only. No production runtime, legal corpus, integrations, evaluation engine, or end-to-end behavior is claimed as implemented or tested.
