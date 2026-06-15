# GeM_Platform_HLD_V1_qwen2-5_32b_20260608-103603


---

## Page 1



**Status: In Progress**

**Approved by:** **Released by:**



**Internal / Confidential / Strictly Confidential**



# Document Revision History


| Ver. | Date       | Changed by         | Modifications                      |
|------|------------|--------------------|------------------------------------|
| 1.0  | 14/04/2026 | GeM Platform Team  | Initial HLD from baseline architecture documents |



## Abbreviations

- AD Azure Active Directory

- ADR Architecture Decision Record

- AKS Azure Kubernetes Service

- API Application Programming Interface

- APIM Azure API Management

- ARB Architecture Review Board

- CDN Content Delivery Network

- CI/CD Continuous Integration / Continuous Deployment

- CORS Cross-Origin Resource Sharing

- CVE Common Vulnerabilities and Exposures

- DDoS Distributed Denial of Service

- DR Disaster Recovery

- HLD High Level Design

- IaC Infrastructure as

- IAM Identity and Access Management

- JWT JSON Web Token

- LLM Large Language Model

- MCP Model Context Protocol

- MFA Multi-Factor Authentication

- MSAL Microsoft Authentication Library

- OOD Object Oriented Design

- OWASP Open Worldwide Application Security Project


---

## Page 2


| POP | Point of Presence |
| --- | --- |
| RACI | Responsible, Accountable, Consulted, Informed |
| RAG | Retrieval Augmented Generation |
| RBAC | Role-Based Access Control |
| REST | Representational State Transfer |
| SAST | Static Application Security Testing |
| SBOM | Software Bill of Materials |
| SDLC | Software Development Life Cycle |
| SPA | Single Page Application |
| SSE | Server-Sent Events |
| SSO | Single Sign-On |
| TLS | Transport Layer Security |
| TTL | Time To Live |
| VNet | Virtual Network |
| WAF | Web Application Firewall |
| XSS | Cross-Site Scripting |


---

## Page 3

- **1 INTRODUCTION ..... 4**

- **2 DESIGN SCOPE ..... 4**

- **3 DESIGN METHODOLOGY ..... 4**

- **4 DESIGN NOTATIONS ..... 5**

- **5 DESIGN CONSIDERATIONS ..... 5**

- **6 DESIGN OVERVIEW ..... 6**

- **7 ARCHITECTURE DESIGN ..... 7**

- **7.1 Subsystem 1 ..... 8**

- **8 USE CASE DESIGN ..... 8**

- **9 INTERFACE DESIGN ..... 9**

- **9.1 User Interface ..... 9**

- **9.2 Component Interface ..... 9**

- **10 DATA DESIGN ..... 10**

- **10.1 Database (applicable if Database Design involved) ..... 10**

- **10.2 Data structure (data types, arrays, and structures) ..... 10**

- **11 DESIGN ALTERNATIVES ..... 11**

- **12 DESIGN FEASIBILITY ..... 11**

- **13 DESIGN TOOLS USED ..... 12**

- **14 ADDITIONAL HARDWARE AND SOFTWARE REQUIRED ..... 12**

- **15 VERIFICATION CRITERIA ..... 13**

- **15.1 Testing Strategy ..... Error! Bookmark not defined.**

- **15.2 Review Strategy ..... Error! Bookmark not defined.**

- **16 TRACEABILITY MATRIX ..... 13**

- **17 REFERENCES ..... 14**


---

## Page 4



## 1 Introduction

The GeM Platform provides a standardized, enterprise-grade foundation for building, deploying, and operating Generative AI applications within Bosch.

This High-Level Design document describes the overall architecture, subsystem decomposition, interface contracts, data design, and verification strategy for the GeM Platform. It serves as the reference architecture for all teams developing on or integrating with the platform.

The platform follows a microservices architecture using Azure PaaS services, Langfuse for LLM observability, and pgvector for semantic search. The architecture supports RAG-based use cases and will evolve to accommodate additional AI services and agent workflow creation tools.

Requirements baseline: GeM\_Detailed\_Requirements.docx.



## 2 Design Scope



**In-scope:**

- • User Interface layer (React SPA, SSO, dynamic use-case tile rendering)

- • Agents & Orchestration layer (n8n, Langfuse tracing)

- • AI Layer (BD LLM Farm, Azure AI Translation Service)

- • Tools layer (MCP, Connectors for JIRA/Docupedia/SharePoint, Web Search)

- • Data Store layer (Cosmos DB, Blob Storage, AI Search, PostgreSQL with pgvector, Redis)

- • Infrastructure layer (AKS, Azure DevOps, IaC)

- • Cross-cutting: Security & Compliance, Monitoring & Analytics



**Out of scope:**

- • Individual use-case application logic (e.g., Smart Translate business rules)

- • End-user training and operational runbooks

- • BD LLM Farm internal architecture (consumed as a service)



**Known constraints:**

- • Architecture is work-in-progress; subject to evolution for agent workflows and additional AI services.

- • Several UI components are partially implemented for demonstration; see Implementation Status in the UI Flow specification (Ref 4).



## 3 Design Methodology

The platform is developed using a microservices architecture pattern combined with DevSecOps practices and trunk-based development.



**Development process:**

- • Trunk-based development with short-lived feature branches

- • Agile/Scrum sprints with weekly platform demonstrations



**Branch naming convention (WIP):**

- • feature/\<ticket-id\>--\<short-desc\>

- • bugfix/\<ticket-id\>--\<short-desc\>

- • hotfix/\<ticket-id\>--\<short-desc\>

- • release/\<version\>


---

## Page 5



**Guiding DevSecOps principles:**

- \(\bullet\) Security by Design - Security controls are embedded at every stage of the SDLC -- not bolted on after development.

- \(\bullet\) Shift Left - Detect defects, vulnerabilities, and misconfigurations as early as possible.

- \(\bullet\) Automation First- Manual processes are error-prone and non-scalable. Automate everything that can be automated.

- \(\bullet\) Defence in Depth - No single control is sufficient. Layer multiple security controls.

- \(\bullet\) Immutable Infrastructure - Never patch running containers. Build new images and replace.

- \(\bullet\) Least Privilege - Grant only the minimum permissions required for a task.

- \(\bullet\) Traceability & Auditability - Every change must be traceable from commit to production.

- \(\bullet\) Environment Parity- Dev, staging, and production environments must be as identical as possible.



## 4 Design Notations

The following diagram types and notations are used throughout this HLD and its companion design artifacts:

- \(\bullet\) Architecture block diagrams -- layered platform views (Section 6, 7)

- \(\bullet\) UML sequence diagrams -- user interaction flows, login-to-landing (Section 8)

- \(\bullet\) Deployment diagrams -- Azure service topology (Section 7)

- \(\bullet\) Technology mapping tables -- solution building blocks (Section 6)

- \(\bullet\) RACI matrices -- **To be updated**

- \(\bullet\) ADR template -- **To be Updated**



## 5 Design Considerations



**Functionality:**

OpenAI-compatible endpoints from BD LLM Farm (chat, embeddings, models), Azure Document Translation, SSO authentication, role-based access control, and LLM observability via Langfuse. Tool-calling supports agenic frameworks (LangGraph, CrewAI, LangChain).



**Reliability:**

Azure Front Door provides DDoS protection (L3/L4), WAF (OWASP Top 10), and CDN caching. Redis session management with TTL-based expiration ensures cache-first lookups minimize database load.



**Usability:**

Seamless SSO via MSAL.js with silent token acquisition. Dynamic, role-aware landing page: interactive tiles for accessible use cases, greyed-out tiles with guidance popups for locked ones. Optimized for minimal clicks.



**Efficiency:**

Redis catalog cache (600s TTL) eliminates redundant database queries. CDN serves static assets from nearest POP. API Management enforces per user (100 req/min) and per-BU (1000 req/min) rate limiting.



**Portability:**

Containerized microservices on AKS with laC-provisioned infrastructure. Environment parity: identical base images and Helm charts across Dev, Staging, and Production; environment-specific values via ConfigMaps/Secrets only.



**Cohesion & Coupling:**

Microservices are independently deployable (User, Knowledge Base, Data Ingestion, Chat/Query, Monitoring, Langfuse Logging). API Management decouples frontend from backend services. Each service owns its data boundary.


---

## Page 6



**Reuse:**

Leverages Azure PaaS, BD LLM Farm, and open-source tools (Langfuse, n8n, pgvector) rather than custom- built equivalents.



**Security:**

Zero-trust ingress via Azure Front Door; JWT validation at APIM; RBAC and pod security at AKS level; Key Vault for secrets. Full details in Architecture Design (Section 7).



**Database & data store considerations:**

Multi-store strategy with per-user scoping. Full data store catalogue and schema in Data Design (Section 10).



**Error handling & resilience:**

- • API Management returns structured error responses (4xx/5xx) with correlation IDs for tracing

- • Redis cache miss triggers transparent fallback to PostgreSQL with automatic cache backfill

- • Session expiry (30 min idle) forces re-authentication; prevents stale authorization state

- • Langfuse traces tagged with severity (error, warning, info) for differentiated retention



**Scalability:**

- • AKS horizontal pod autoscaling based on CPU/memory utilization for backend services

- • Azure Front Door distributes load across POPs globally

- • Redis and Cosmos DB scale independently of compute tier

- • Stateless microservices enable linear horizontal scale-out



**Dynamic behaviour:**

- • Silent SSO token acquisition and refresh via MSAL.js

- • SSE streaming for chat completions (stream: true)

- • Rolling deployments with immutable container images

- • Session lifecycle: created on login, flushed on logout or token expiry



## 6 Design overview

The GeM Platform is organized into six functional layers with two cross-cutting pillars.


---

## Page 7



**Layer 1 – User Interface**

Entry points for end users via Chat, API, and Application interfaces. Technology: Azure Static Web Apps, Azure App Service, REST.



**Layer 2 – Agents & Orchestration**

Workflow creation leveraging platform tools, APIs, and AI services. Technology: n8n, Langfuse.



**Layer 3 – AI Layer**

LLM backbone (BD LLM Farm: GPT, Gemini, Claude etc.), Open Source LLMs and SLMs and AI services (Azure Translation). OpenAI-compatible endpoints with tool-calling support.



**Layer 4 – Tools**

MCP, Connectors (JIRA, Docupedia, SharePoint), Web Search.



**Layer 5 – Data Store**

Persistence via Cosmos DB, Blob Storage, AI Search, PostgreSQL/pgvector, Redis. Details in Section 10.



**Layer 6 – Infrastructure**

AKS, Azure DevOps, IaC — container orchestration, CI/CD, backup & DR, autoscaling, monitoring.



**Cross-Cutting Pillar A – Security & Compliance**

Guardrails, IAM (SSO, RBAC, MFA), API Management (rate limiting, policies), Key Vault.



**Cross-Cutting Pillar B – Monitoring & Analytics**

Usage monitoring, cost analytics, model governance, agent tracing (self-hosted Langfuse).



## 7 Architecture Design

This section decomposes the platform into its constituent subsystems and modules within the Azure deployment topology. (WIP)


*[Figure detected]*
Figure: System Architecture Diagram

The diagram illustrates a multi-tiered, cloud-based system architecture hosted on Azure. The architecture is divided into logical layers and components, with explicit data flows and service interactions. Key elements are:

1. User and Interface Layer:
   - Authorized User: The initiator of requests.
   - Frontend App: The user-facing interface that interacts with the API Gateway.

2. API Management Layer:
   - Azure API Management: Hosts the API Gateway, which acts as a central entry point.
   - API Gateway: Routes requests to various backend services.

3. Backend Service Layer (within Azure Virtual Network):
   - Azure Virtual Network (VNet): Provides network isolation for services.
   - Azure Kubernetes Service (AKS) / Azure App Service: Hosts microservices.
   - User Service: Manages user-related metadata.
   - Knowledge Base Service: Manages knowledge base metadata and file uploads.
   - Data Ingestion Service: Processes chat history and generates embeddings.
   - Chat/Query Service: Handles user queries and calls external LLMs.
   - Monitoring Service: Queries logs for monitoring purposes.

4. Data Storage Components:
   - Azure Cosmos DB: Stores user and knowledge base metadata.
   - Azure Blob Storage: Stores file uploads.
   - Azure Database for PostgreSQL with pgvector: Stores embeddings and chat history.

5. Logging & Monitoring Layer:
   - Langfuse Logging Service: Aggregates logs from various services.
   - Langfuse on Azure VM: Receives logs and stores data.
   - Langfuse Postgres DB: Stores the logging data persistently.

6. External Services:
   - BD LLMFARM: An external Large Language Model (LLM) service called by the Chat/Query Service.

Data Flow:
- User requests go through the Frontend App → API Gateway.
- API Gateway routes to relevant services:
  - User Service → Azure Cosmos DB.
  - Knowledge Base Service → Azure Blob Storage and Azure PostgreSQL.
  - Data Ingestion Service → Azure PostgreSQL (embeddings).
  - Chat/Query Service → BD LLMFARM (LLM call) and Langfuse Logging Service.
  - Monitoring Service → Langfuse Logging Service.
- Langfuse Logging Service → Langfuse on Azure VM → Langfuse Postgres DB.

This architecture supports scalable, secure, and monitored services with integrated logging and external AI capabilities.


---

## Page 8



## 7.1 Subsystem 1



**Platform Core Services (Azure VNet)**

Inputs: HTTPS requests via Front Door/APIM; Bearer tokens (JWT); user documents

Outputs: JSON API responses; session tokens; cached catalog data; Langfuse traces; embeddings

Scope: Platform backbone -- shared across all use cases

Reusability: Yes -- all services expose REST APIs for authorized clients

**Microservices within AKS / App Service:**

- • User Service -- authentication; stores user & KB metadata (Cosmos DB)

- • Knowledge Base Service -- file uploads (Blob Storage); KB metadata (Cosmos DB)

- • Data Ingestion Service -- document processing; embeddings (PostgreSQL/pgvector); Langfuse

- • Chat/Query Service -- RAG: retrieves embeddings, calls LLM Farm, stores chat history (Cosmos DB)

- • Monitoring Service -- queries Langfuse Logging Service

- • Langfuse Logging Service -- aggregates traces from all services



### 7.1.1 Module 1



**AI Layer API Module**

Inputs: Authenticated requests; chat messages; embedding requests; translation documents

Outputs: Chat completions (streaming/non-streaming); embedding vectors; translation status; model listings

Scope: AI gateway for all use cases

Reusability: Yes

Provides a unified, OpenAI-compatible interface to BD LLM Farm and Azure AI Services. Supports chat
completions, embeddings, model discovery, and document translation with Langfuse logging on every request.



### 7.1.2 Module 2



**Authentication & Session Module**

Inputs: Azure AD tokens (ID, Access); session IDs; role claims

Outputs: Validated user context; Redis session objects; use-case entitlement lists

Scope: Shared across all use cases

Reusability: Yes

Handles SSO via MSAL.js/Azure AD, JWT validation at APIM, session lifecycle in Redis, and role-based
access control against the UseCaseCatalog.



## 8 Use case Design

The primary use case covers the user journey from login to use-case workspace access.

The sequence diagram is visible here <u>UserInterfaceFlow-Logintolanding-GeM-DocupediaII</u>



**User Accesses the Platform**

HTTPS request hits Azure Front Door: TLS 1.2 termination, WAF inspection (OWASP Top 10), DDoS
protection (L3/L4), CDN cache check. React SPA loads; MSAL.js checks for cached Azure AD session.



**Silent SSO & Token Issuance**


---

## Page 9

Azure AD recognizes the enterprise SSO session and issues ID Token (identity) and Access Token (role claims, use-case entitlements such as SmartTranslate\_User, BasicChatbot\_Admin). If expired, redirects to corporate login.



### Token Decode & API Request

MSAL.js decodes JWT, extracts roles[]. SPA calls GET /api/usecases?roles=...&env=Prod through Browser \(\rightarrow\) Front Door (WAF) \(\rightarrow\) APIM (JWT validation, rate limiting) \(\rightarrow\) App Service.



### Catalog Query & Cache Hydration

Backend queries UseCaseCatalog (PGSQL) matching roles against configured\_roles. Returns accessible and locked sets. Free use cases always accessible. Results cached in Redis (SETEX catalog:{userId} 600).



### Session Creation

POST /api/session creates server-side session in Redis: { tokenRef, accessibleIds[], ttl }. Flushed on logout or 30-min idle timeout.



### Dynamic UI Rendering

Accessible tiles: interactive elements. Locked tiles: greyed-out with guidance popup (description, unlock steps, contact card, pre-filled email). Clicking accessible tile validates session via Redis before launching workspace.



## 9 Interface Design



### 9.1 User Interface

React SPA hosted on Azure Static Web Apps.



**Key characteristics:**

- \(\bullet\) SSO login via MSAL.js with Azure AD; silent token acquisition

- \(\bullet\) Role-aware landing page with dynamic tile rendering

- \(\bullet\) Admin view: accessible tiles + consumption cost dashboard link

- \(\bullet\) User view: accessible tiles; locked tiles with guidance popups

- \(\bullet\) Responsive,minimal click count

- \(\bullet\) Dynamic UI generation from access token claims (minimal hardcoding)



### 9.2 Component Interface



**API Gateway (Azure API Management):**

- \(\bullet\) Deployed in VNet; inbound policies: validate-jwt, rate-limit-by-key, cors, set-header

- \(\bullet\) Path-based versioning (/v1/, /v2/); per-BU subscription keys for chargeback

- \(\bullet\) Throttling: 100 req/min per user, 1000 req/min per BU

- \(\bullet\) Application Insights integration for request tracing



**API Endpoints:**



**Authentication:**

- \(\bullet\) GET /api/v1/auth/guide -- Public integration guide (tenant, client IDs, flows)

- \(\bullet\) POST /api/v1/auth/login -- Validate Bearer token; return user context (delegated + app-only)

- \(\bullet\) GET /api/v1/auth/me -- Authenticated user profile from JWT



**LLM:**


---

## Page 10

- \(\bullet\) GET /api/v1/llm/models -- List registered models (OpenAI-compatible format)

- \(\bullet\) POST /api/v1/llm/chat/completions -- Chat completion via LLM Farm; supports stream:true (SSE)



**Translation:**

- \(\bullet\) POST /api/v1/translate/{full_path:path} -- Proxy to Azure Document Translation; Langfuse traced



**Secrets Management (Key Vault):**

- \(\bullet\) Stores connection strings, Redis keys, API keys, TLS certificates

- \(\bullet\) Diagnostic logging to Log Analytics; auto-rotation every 90 days (production)



## 10Data design



### 10.1 Database (applicable if Database Design involved)

The platform uses a polyglot persistence strategy. Each store is selected for its data access pattern:



**Azure Cosmos DB (NoSQL):**

User profiles, Knowledge Base metadata, chat history. Chosen for flexible schema, global distribution, and low-latency point reads.



**Azure Database for PostgreSQL with pgvector:**

Vector embeddings for semantic search/RAG. Langfuse persistent logging. Chosen for pgvector extension support and relational query capability.



**Azure Blob Storage:**

Uploaded documents, hourly Langfuse trace exports. Chosen for cost-effective unstructured data storage.



**Azure Cache for Redis:**

Session store (session:{sessionId} → tokenRef, accessibleIds[], TTL) and catalog cache (catalog:{userId}, 600s TTL). Chosen for sub-millisecond latency.



**Azure AI Search:**

Knowledge base search index. Chosen for integrated vector + keyword hybrid search.



**UseCaseCatalog schema (PGSQL):**

- \(\bullet\) id (INT PK) -- unique identifier

- \(\bullet\) name (VARCHAR) -- display name

- \(\bullet\) category (VARCHAR) -- grouping

- \(\bullet\) configured_roles (JSON) -- roles granting access

- \(\bullet\) message (TEXT) -- denial guidance

- \(\bullet\) environment (TEXT) -- Dev / QA / Prod

- \(\bullet\) pricing_model (TEXT) -- Free / Paid



## 10.2 Data structure (data types, arrays, and structures)

Principal data contracts exchanged across service boundaries:



**UserInfoResponse (/auth/login, /auth/me):**

{ oid, name, email, roles[], scopes, token_type, claims{} }


---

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


---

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


---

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


---

## Page 14

A detailed requirement-to-design traceability matrix is maintained as a separate artifact and linked to this document.



## 17 References

- Ref 1. GeM_Detailed_Requirements.docx — Requirements baseline (Requirement_document_baseline)

- Ref 2. GeM platform Functional View (Docupedia, v12, Apr 2026) — Functional architecture (GeM platform Functional View - GeM - Docupedia II)

- Ref 3. GeM Platform Architecture and demo outcomes (Docupedia, v56, Apr 2026) — Architecture & DevSecOps (GeM Platform Architecture and demo outcomes - GeM - Docupedia II)

- Ref 4. User Interface Flow – Login to landing (Docupedia, v26, Apr 2026) — UI flow specification (User Interface Flow -Login to landing - GeM - Docupedia II)

- Ref 5. GeM Platform AI Gateway – Swagger UI — API documentation (GeM Platform AI Gateway - Swagger UI)

- Ref 6. Azure Front Door — https://learn.microsoft.com/en-us/azure/frontdoor/

- Ref 7. MSAL.js — https://learn.microsoft.com/en-us/azure/active-directory/develop/msal-js-overview

- Ref 8. Langfuse — https://langfuse.com/docs

- Ref 9. GeM 2UT — Release 1.1.2 (GeM/GeM-Releases)
