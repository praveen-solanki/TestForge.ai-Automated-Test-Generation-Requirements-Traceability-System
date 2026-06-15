## Page 12

- \(\bullet\) React SPA with dynamic tile rendering (admin + user views)

- \(\bullet\) Smart Translate app using platform translation endpoints

- \(\bullet\) JIRA chatbot using platform LLM endpoints with Langfuse logging



**Capabilities verified in production-like environment:**

- \(\bullet\) AI layer: OpenAI-compatible chat, embeddings (text-embedding-ada-002), tool-calling

- \(\bullet\) Translation: text and document translation with glossary support

- \(\bullet\) Auth: SSO with role-based access control via Azure AD App Roles

- \(\bullet\) Observability: Langfuse tracing with hourly Blob export; Swagger UI for all endpoints



**Architectural precedent:**

The microservices-on-AKS pattern, Redis session management, and APIM gateway topology follow established Azure reference architectures with proven production track records.



## 13Design Tools used



**Design & Documentation:**

- \(\bullet\) draw.io -- architecture and deployment diagrams

- \(\bullet\) Swagger UI -- API documentation (GeM Platform AI Gateway)

- \(\bullet\) Docupedia (Confluence) -- design specifications and ADRs



**Development & Build:**

- \(\bullet\) Github Enterprise -- CI/CD pipelines, work item tracking, branch policies

- \(\bullet\) uv (Astral) -- Python package management and deterministic locking

- \(\bullet\) Docker / AKS -- containerized build and deployment

- \(\bullet\) Helm -- Kubernetes deployment configuration

- \(\bullet\) Github Copilot -- For development assistance

- \(\bullet\) GeM code2UT extensions -- For creating test cases and generating coverage report



**Quality & Security:**

See Verification Criteria (Section 15) for the complete toolchain. Key tools: ruff, mypy, pytest, SonarQube, Grype/Snyk, gitleaks, GeM 2UT.



## 14Additional Hardware and Software required

All infrastructure runs on Azure. The following services are required beyond standard development tooling:



**Compute:**

AKS (microservices), App Service (backend API), Static Web Apps (SPA), VM (Langfuse host)



**Networking & Security:**

Front Door (CDN/WAF/DDoS), API Management (gateway), VNet, Key Vault, AI Guardrails, Defender for Cloud



**Data:**

Cosmos DB, PostgreSQL (pgvector), Blob Storage, Redis Cache, AI Search
