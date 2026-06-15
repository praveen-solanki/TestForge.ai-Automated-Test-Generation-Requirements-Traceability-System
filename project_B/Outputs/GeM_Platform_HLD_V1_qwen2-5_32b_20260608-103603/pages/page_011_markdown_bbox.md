## Page 11



**UseCaseResponse (/api/usecases):**

{ accessibleUseCases: [{ id, name, category }], lockedUseCases: [{ id, name, category }] }



**Session Object (Redis):**

session:{sessionId} → { tokenRef, accessibleIds[], ttl }



**Catalog Cache (Redis):**

catalog:{userId} → { accessible: [...], locked: [...] } (TTL: 600s)



**ChatCompletionRequest:**

{ model, messages: [{ role, content }], stream: bool }



**ChatCompletionResponse:**

{ id, object, choices: [{ index, message: { role, content }, finish\_reason }] }



**BatchTranslationRequest:**

{ inputs: [{ source: { sourceUrl }, targets: [{ targetUrl, language }] }] }



## 11Design Alternatives



**Decision 1 — Role format (decided 23/02/2026):**

Option A - Use-case-specific AD roles (SELECTED): Avoids additional mapping tables; roles like SmartTranslate\_User assigned directly in Azure AD. Trade-off: role management grows linearly with use cases and environments; token size increases.

Option B - Generic user/admin roles with DB mapping: Simpler role maintenance but requires a user-to- usecase mapping table and manual updates that scale poorly.



**Decision 2 — Vulnerability scanning tooling:**

Grype / Snyk selected over Trivy. Rationale: Trivy has had its own published CVEs (CVE-2022-23648, CVE- 2023-1767). To be validated with Security Team.



**Decision 3 — Python package management:**

uv (Astral) selected over pip/pip-tools/poetry. Rationale: deterministic locking, 10-100\(\times\) faster resolution, unified workflow, auditable lock file.



**Decision 4 — LLM observability:**

Self-hosted Langfuse on Azure VM selected over vendor SaaS alternatives. Rationale: data residency control, no external data egress, customizable dashboards. Power BI under evaluation for business-user reporting layer.

Note: All significant decisions are documented as ADRs in docs/adr/ per the governance model (Section 3).



## 12Design Feasibility

Feasibility has been validated through prototyping and incremental delivery:



**Prototypes delivered:**

- • Streamlit chat app with SSO login and model selection (GPT-4o, GPT-4o-mini)
