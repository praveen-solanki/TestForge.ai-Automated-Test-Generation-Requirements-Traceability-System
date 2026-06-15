## Page 13



**AI:**

BD LLM Farm (GPT-4o, GPT-4o-mini, Gemini, Claude, Mistral), Azure AI Service (Translation)



**Monitoring:**

Langfuse (self-hosted, VM + PostgreSQL), Application Insights, Log Analytics Workspace



**15Verification Criteria**



**15.1 Testing Strategy**



**Unit Testing:**

Framework: pytest. Minimum 80% line coverage enforced as CI quality gate. GeM 2UT extension used for Al-assisted test generation.



Dependency & Vulnerability Scanning:

Dependencies pinned via uv.lock. pip-audit / safety run pre-push. CI blocks merge on CRITICAL/HIGH CVEs (Grype / Snyk). SBOM generated per build (syft / cyclonedx-bom).



**Static Analysis &  Quality:**

Linting (ruff), formatting (black/ruff-format), type checking (mypy). SonarQube quality gate: 0 new bugs/vulnerabilities, ≤3% duplication, maintainability ≥ A. Cyclomatic complexity ≤10, cognitive complexity ≤15.



**Pre-Commit Hooks:**

Mandatory .pre-commit-config.yaml: ruff, ruff-format, mypy, gitleaks, pytest (coverage gate). CI also runs pre- commit run --all-files as a backstop.



**Test Environments:**

Dev, QA, Production with environment parity (same base images, Helm charts). Environment-specific values only via ConfigMaps/Secrets.



**15.2 Review Strategy**



**HLD Review:**

This document is reviewed by the Architecture Review Board (ARB) as part of the bi-weekly cadence. Approval requires sign-off from Platform Architect and Security Manager.



**Pull Request Requirements:**

- • Target dev branch; never push directly to main

- • Minimum: 1 peer reviewer + 1 Tech Lead approver

- • uv.lock changes must document dependency rationale in PR description



**Exception process:**

Waivers for quality gates require ARB approval (max 90 days). CRITICAL vulnerabilities and secret exposure are non-negotiable blockers with no waiver path.



**16Traceability Matrix**

Requirements baseline: <u>GeM_Requirement_doc</u>



**Traceability mechanisms: (TO be updated)**
