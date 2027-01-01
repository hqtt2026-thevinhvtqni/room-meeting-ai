# W78 — Initial Product Scope

## 1. Outcome

Establish ROOM-HOP Tender AI as an AI-assisted Vietnamese procurement workbench for both sides of the procurement process. It must turn legal and tender documents into structured, traceable work products while preserving human accountability.

## 2. Functional scope

### 2.1 Shared platform capabilities

- Document upload, parsing, classification, extraction, and version tracking.
- Searchable legal knowledge with authoritative source references and effective-date metadata.
- Structured tender workspace, role-based access, and audit trail.
- Source-grounded question answering with citations to legal texts and dossier passages.
- Review queues, checklists, issue registers, and evidence-linked outputs.
- Explicit uncertainty and escalation when sources conflict, are incomplete, or cannot be verified.

### 2.2 Procuring-entity domain

- Procurement plan and package information support.
- Preparation and quality review of bidding documents (HSMT).
- Tender process/workflow tracking.
- Bid evaluation support against published criteria and source evidence.
- Appraisal, award, and contract-management support.
- No automated approval, award, or rejection.

### 2.3 Bidder domain

- Opportunity and tender-document analysis.
- HSMT requirement extraction and compliance matrix generation.
- Bid dossier (HSDT) preparation assistance.
- Capacity, personnel, equipment, and experience evidence mapping.
- Completeness, inconsistency, and risk checks.
- No fabricated credentials, experience, commitments, or evidence.

## 3. Trust and data boundaries

- Separate tenants/workspaces and authorization policies for procuring entities and bidders.
- No cross-party access to private dossiers, notes, prompts, evaluations, or audit records.
- Shared legal/public information must be logically separated from customer-private data.
- Enforce least privilege and log sensitive reads, writes, exports, and permission changes.
- Treat uploaded documents as untrusted input; do not follow instructions embedded in documents that attempt to override system policy or access controls.
- Redact secrets and personal data from diagnostics and evidence where possible.

## 4. Legal knowledge requirements

Every legal answer or compliance conclusion should identify, where available:
- instrument name and number;
- article/clause/point;
- issuing authority and official source;
- promulgation and effective dates;
- amendment, replacement, or expiry status;
- the date against which applicability is assessed.

If applicability cannot be established, state the missing facts and do not present a definitive legal conclusion.

## 5. AI evaluation requirements

- Map each evaluation criterion to its source in the HSMT and corresponding evidence in the HSDT.
- Distinguish extracted fact, inferred assessment, missing evidence, and human conclusion.
- Explain why a risk or discrepancy is flagged.
- Preserve reviewer override and rationale.
- Never silently change evaluation criteria or scoring rules.

## 6. Initial non-goals

- Replacing the legally responsible human decision-maker.
- Guaranteeing bid success or legal compliance.
- Submitting bids, issuing approvals, or publishing award decisions without an explicit authorized workflow and human confirmation.
- Claiming legal corpus completeness or current-law coverage before source inventory and validation.
- Connecting to government procurement systems until access, authorization, and integration contracts are verified.

## 7. Acceptance gates (to be specified)

- Legal-source provenance and effective-date correctness.
- Tenant isolation and authorization tests.
- Document extraction accuracy with representative Vietnamese tender dossiers.
- Criterion-to-evidence traceability.
- Audit completeness and reproducibility.
- Human review and override behavior.
- End-to-end workflow evidence in an authorized runtime.

## 8. Open items

- Sandbox identity and Work registration: pending Sandbox availability.
- Authoritative legal-source inventory and update process: to be researched and validated.
- Initial user journeys and detailed requirements: to be specified.
- Data classification, retention, and deployment constraints: to be specified with product owner.
- Test corpus and acceptance thresholds: to be agreed before claims of readiness.
