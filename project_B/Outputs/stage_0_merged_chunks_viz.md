# Merged Chunking Visualization Report (Deduplicated Headers)

## CHUNK 1 | Concept Declaration
- **Page:** 1
- **Section:** 1 Introduction
- **Subsections Included:** N/A
- **Size:** 761 characters

```text
The GeM Platform provides a standardized, enterprise-grade foundation for building, deploying, and operating Generative AI applications within Bosch. This High-Level Design document describes the overall architecture, subsystem decomposition, interface contracts, data design, and verification strategy for the GeM Platform. It serves as the reference architecture for all teams developing on or integrating with the platform. The platform follows a microservices architecture using Azure PaaS services, Langfuse for LLM observability, and pgvector for semantic search. The architecture supports RAG-based use cases and will evolve to accommodate additional AI services and agent workflow creation tools. Requirements baseline: GeM\_Detailed\_Requirements.docx.
```

---

## CHUNK 2 | List-Block
- **Page:** 1
- **Section:** 2 Design Scope
- **Subsections Included:** ['**In-scope:**', '**Out of scope:**', '**Known constraints:**']
- **Size:** 1121 characters

```text
[Subsection: **In-scope:**]
- \(\bullet\) User Interface layer (React SPA, SSO, dynamic use-case tile rendering)
- \(\bullet\) Agents & Orchestration layer (n8n, Langfuse tracing)
- \(\bullet\) AI Layer (BD LLM Farm, Azure AI Translation Service)
- \(\bullet\) Tools layer (MCP, Connectors for JIRA/Docupedia/SharePoint, Web Search)
- \(\bullet\) Data Store layer (Cosmos DB, Blob Storage, AI Search, PostgreSQL with pgvector, Redis)
- \(\bullet\) Infrastructure layer (AKS, Azure DevOps, IaC)
- \(\bullet\) Cross-cutting: Security & Compliance, Monitoring & Analytics

[Subsection: **Out of scope:**]
- \(\bullet\) Individual use-case application logic (e.g., Smart Translate business rules)
- \(\bullet\) End-user training and operational runbooks
- \(\bullet\) BD LLM Farm internal architecture (consumed as a service)

[Subsection: **Known constraints:**]
- \(\bullet\) Architecture is work-in-progress; subject to evolution for agent workflows and additional AI services.
- \(\bullet\) Several UI components are partially implemented for demonstration; see Implementation Status in the UI Flow specification (Ref 4).
```

---

## CHUNK 3 | List Block
- **Page:** 1
- **Section:** 3 Design Methodology
- **Subsections Included:** ['**Development process:**', '**Branch naming convention (WIP):**', '**Guiding DevSecOps principles:**']
- **Size:** 1463 characters

```text
The platform is developed using a microservices architecture pattern combined with DevSecOps practices and trunk-based development.

[Subsection: **Development process:**]
- \(\bullet\) Trunk-based development with short-lived feature branches
- \(\bullet\) Agile/Scrum sprints with weekly platform demonstrations

[Subsection: **Branch naming convention (WIP):**]
- \(\bullet\) feature/\<ticket-id\>--\<short-desc\>
- \(\bullet\) bugfix/\<ticket-id\>--\<short-desc\>
- \(\bullet\) hotfix/\<ticket-id\>--\<short-desc\>
- \(\bullet\) release/\<version\>

[Subsection: **Guiding DevSecOps principles:**]
- \(\bullet\) Security by Design - Security controls are embedded at every stage of the SDLC -- not bolted on after development.
- \(\bullet\) Shift Left - Detect defects, vulnerabilities, and misconfigurations as early as possible.
- \(\bullet\) Automation First- Manual processes are error-prone and non-scalable. Automate everything that can be automated.
- \(\bullet\) Defence in Depth - No single control is sufficient. Layer multiple security controls.
- \(\bullet\) Immutable Infrastructure - Never patch running containers. Build new images and replace.
- \(\bullet\) Least Privilege - Grant only the minimum permissions required for a task.
- \(\bullet\) Traceability & Auditability - Every change must be traceable from commit to production.
- \(\bullet\) Environment Parity- Dev, staging, and production environments must be as identical as possible.
```

---

## CHUNK 4 | List-Block
- **Page:** 2
- **Section:** 4 Design Notations
- **Subsections Included:** N/A
- **Size:** 531 characters

```text
- \(\bullet\) Architecture block diagrams -- layered platform views (Section 6, 7)
- \(\bullet\) UML sequence diagrams -- user interaction flows, login-to-landing (Section 8)
- \(\bullet\) Deployment diagrams -- Azure service topology (Section 7)
- \(\bullet\) Technology mapping tables -- solution building blocks (Section 6)
- \(\bullet\) RACI matrices -- **To be updated**
- \(\bullet\) ADR template -- **To be Updated**

The following diagram types and notations are used throughout this HLD and its companion design artifacts:
```

---

## CHUNK 5 | Concept Declaration
- **Page:** 2
- **Section:** 5 Design Considerations
- **Subsections Included:** ['**Functionality:**', '**Reliability:**', '**Usability:**', '**Efficiency:**', '**Portability:**', '**Cohesion & Coupling:**', '**Reuse:**', '**Security:**', '**Database & data store considerations:**']
- **Size:** 2024 characters

```text
[Subsection: **Functionality:**]
OpenAI-compatible endpoints from BD LLM Farm (chat, embeddings, models), Azure Document Translation, SSO authentication, role-based access control, and LLM observability via Langfuse. Tool-calling supports agenic frameworks (LangGraph, CrewAI, LangChain).

[Subsection: **Reliability:**]
Azure Front Door provides DDoS protection (L3/L4), WAF (OWASP Top 10), and CDN caching. Redis session management with TTL-based expiration ensures cache-first lookups minimize database load.

[Subsection: **Usability:**]
Seamless SSO via MSAL.js with silent token acquisition. Dynamic, role-aware landing page: interactive tiles for accessible use cases, greyed-out tiles with guidance popups for locked ones. Optimized for minimal clicks.

[Subsection: **Efficiency:**]
Redis catalog cache (600s TTL) eliminates redundant database queries. CDN serves static assets from nearest POP. API Management enforces per user (100 req/min) and per-BU (1000 req/min) rate limiting.

[Subsection: **Portability:**]
Containerized microservices on AKS with laC-provisioned infrastructure. Environment parity: identical base images and Helm charts across Dev, Staging, and Production; environment-specific values via ConfigMaps/Secrets only.

[Subsection: **Cohesion & Coupling:**]
Microservices are independently deployable (User, Knowledge Base, Data Ingestion, Chat/Query, Monitoring, Langfuse Logging). API Management decouples frontend from backend services. Each service owns its data boundary.

[Subsection: **Reuse:**]
Leverages Azure PaaS, BD LLM Farm, and open-source tools (Langfuse, n8n, pgvector) rather than custom- built equivalents.

[Subsection: **Security:**]
Zero-trust ingress via Azure Front Door; JWT validation at APIM; RBAC and pod security at AKS level; Key Vault for secrets. Full details in Architecture Design (Section 7).

[Subsection: **Database & data store considerations:**]
Multi-store strategy with per-user scoping. Full data store catalogue and schema in Data Design (Section 10).
```

---

## CHUNK 6 | List-Block
- **Page:** 3
- **Section:** 5 Design Considerations
- **Subsections Included:** ['**Error handling & resilience:**', '**Scalability:**', '**Dynamic behaviour:**']
- **Size:** 1007 characters

```text
[Subsection: **Error handling & resilience:**]
- • API Management returns structured error responses (4xx/5xx) with correlation IDs for tracing
- • Redis cache miss triggers transparent fallback to PostgreSQL with automatic cache backfill
- • Session expiry (30 min idle) forces re-authentication; prevents stale authorization state
- • Langfuse traces tagged with severity (error, warning, info) for differentiated retention

[Subsection: **Scalability:**]
- • AKS horizontal pod autoscaling based on CPU/memory utilization for backend services
- • Azure Front Door distributes load across POPs globally
- • Redis and Cosmos DB scale independently of compute tier
- • Stateless microservices enable linear horizontal scale-out

[Subsection: **Dynamic behaviour:**]
- • Silent SSO token acquisition and refresh via MSAL.js
- • SSE streaming for chat completions (stream: true)
- • Rolling deployments with immutable container images
- • Session lifecycle: created on login, flushed on logout or token expiry
```

---

## CHUNK 7 | List Block
- **Page:** 3
- **Section:** 6 Design overview
- **Subsections Included:** ['**Layer 1 – User Interface**', '**Layer 2 – Agents & Orchestration**', '**Layer 3 – AI Layer**', '**Layer 4 – Tools**', '**Layer 5 – Data Store**', '**Layer 6 – Infrastructure**', '**Cross-Cutting Pillar A – Security & Compliance**', '**Cross-Cutting Pillar B – Monitoring & Analytics**']
- **Size:** 1305 characters

```text
The GeM Platform is organized into six functional layers with two cross-cutting pillars.

[Subsection: **Layer 1 – User Interface**]
Entry points for end users via Chat, API, and Application interfaces. Technology: Azure Static Web Apps, Azure App Service, REST.

[Subsection: **Layer 2 – Agents & Orchestration**]
Workflow creation leveraging platform tools, APIs, and AI services. Technology: n8n, Langfuse.

[Subsection: **Layer 3 – AI Layer**]
LLM backbone (BD LLM Farm: GPT, Gemini, Claude etc.), Open Source LLMs and SLMs and AI services (Azure Translation). OpenAI-compatible endpoints with tool-calling support.

[Subsection: **Layer 4 – Tools**]
MCP, Connectors (JIRA, Docupedia, SharePoint), Web Search.

[Subsection: **Layer 5 – Data Store**]
Persistence via Cosmos DB, Blob Storage, AI Search, PostgreSQL/pgvector, Redis. Details in Section 10.

[Subsection: **Layer 6 – Infrastructure**]
AKS, Azure DevOps, IaC — container orchestration, CI/CD, backup & DR, autoscaling, monitoring.

[Subsection: **Cross-Cutting Pillar A – Security & Compliance**]
Guardrails, IAM (SSO, RBAC, MFA), API Management (rate limiting, policies), Key Vault.

[Subsection: **Cross-Cutting Pillar B – Monitoring & Analytics**]
Usage monitoring, cost analytics, model governance, agent tracing (self-hosted Langfuse).
```

---

## CHUNK 8 | Concept Declaration
- **Page:** 4
- **Section:** 7 Architecture Design
- **Subsections Included:** ['**Platform Core Services (Azure VNet)**', '**AI Layer API Module**', '**Authentication & Session Module**']
- **Size:** 1886 characters

```text
This section decomposes the platform into its constituent subsystems and modules within the Azure deployment topology. (WIP)

[Subsection: **Platform Core Services (Azure VNet)**]
- • User Service — authentication; stores user & KB metadata (Cosmos DB)
- • Knowledge Base Service — file uploads (Blob Storage); KB metadata (Cosmos DB)
- • Data Ingestion Service — document processing; embeddings (PostgreSQL/pgvector); Langfuse
- • Chat/Query Service — RAG: retrieves embeddings, calls LLM Farm, stores chat history (Cosmos DB)
- • Monitoring Service — queries Langfuse Logging Service
- • Langfuse Logging Service — aggregates traces from all services

Inputs: HTTPS requests via Front Door/APIM; Bearer tokens (JWT); user documents Outputs: JSON API responses; session tokens; cached catalog data; Langfuse traces; embeddings Scope: Platform backbone — shared across all use cases Reusability: Yes — all services expose REST APIs for authorized clients **Microservices within AKS / App Service:**

[Subsection: **AI Layer API Module**]
Inputs: Authenticated requests; chat messages; embedding requests; translation documents Outputs: Chat completions (streaming/non-streaming); embedding vectors; translation status; model listings Scope: AI gateway for all use cases Reusability: Yes Provides a unified, OpenAI-compatible interface to BD LLM Farm and Azure AI Services. Supports chat
completions, embeddings, model discovery, and document translation with Langfuse logging on every request.

[Subsection: **Authentication & Session Module**]
Inputs: Azure AD tokens (ID, Access); session IDs; role claims Outputs: Validated user context; Redis session objects; use-case entitlement lists Scope: Shared across all use cases Reusability: Yes Handles SSO via MSAL.js/Azure AD, JWT validation at APIM, session lifecycle in Redis, and role-based
access control against the UseCaseCatalog.
```

---

## CHUNK 9 | Concept Declaration
- **Page:** 5
- **Section:** 8 Use case Design
- **Subsections Included:** ['**User Accesses the Platform**', '**Silent SSO & Token Issuance**', 'Token Decode & API Request', 'Catalog Query & Cache Hydration', 'Session Creation', 'Dynamic UI Rendering']
- **Size:** 1628 characters

```text
The primary use case covers the user journey from login to use-case workspace access. The sequence diagram is visible here <u>UserInterfaceFlow-Logintolanding-GeM-DocupediaII</u>

[Subsection: **User Accesses the Platform**]
HTTPS request hits Azure Front Door: TLS 1.2 termination, WAF inspection (OWASP Top 10), DDoS
protection (L3/L4), CDN cache check. React SPA loads; MSAL.js checks for cached Azure AD session.

[Subsection: **Silent SSO & Token Issuance**]
Azure AD recognizes the enterprise SSO session and issues ID Token (identity) and Access Token (role claims, use-case entitlements such as SmartTranslate\_User, BasicChatbot\_Admin). If expired, redirects to corporate login.

[Subsection: Token Decode & API Request]
MSAL.js decodes JWT, extracts roles[]. SPA calls GET /api/usecases?roles=...&env=Prod through Browser \(\rightarrow\) Front Door (WAF) \(\rightarrow\) APIM (JWT validation, rate limiting) \(\rightarrow\) App Service.

[Subsection: Catalog Query & Cache Hydration]
Backend queries UseCaseCatalog (PGSQL) matching roles against configured\_roles. Returns accessible and locked sets. Free use cases always accessible. Results cached in Redis (SETEX catalog:{userId} 600).

[Subsection: Session Creation]
POST /api/session creates server-side session in Redis: { tokenRef, accessibleIds[], ttl }. Flushed on logout or 30-min idle timeout.

[Subsection: Dynamic UI Rendering]
Accessible tiles: interactive elements. Locked tiles: greyed-out with guidance popup (description, unlock steps, contact card, pre-filled email). Clicking accessible tile validates session via Redis before launching workspace.
```

---

## CHUNK 10 | Concept Declaration
- **Page:** 6
- **Section:** 9 Interface Design
- **Subsections Included:** ['9.1 User Interface', '**Key characteristics:**', '**API Gateway (Azure API Management):**', '**Authentication:**', '**LLM:**', '**Translation:**', '**Secrets Management (Key Vault):**']
- **Size:** 1813 characters

```text
[Subsection: 9.1 User Interface]
React SPA hosted on Azure Static Web Apps.

[Subsection: **Key characteristics:**]
- \(\bullet\) SSO login via MSAL.js with Azure AD; silent token acquisition
- \(\bullet\) Role-aware landing page with dynamic tile rendering
- \(\bullet\) Admin view: accessible tiles + consumption cost dashboard link
- \(\bullet\) User view: accessible tiles; locked tiles with guidance popups
- \(\bullet\) Responsive,minimal click count
- \(\bullet\) Dynamic UI generation from access token claims (minimal hardcoding)

[Subsection: **API Gateway (Azure API Management):**]
- \(\bullet\) Deployed in VNet; inbound policies: validate-jwt, rate-limit-by-key, cors, set-header
- \(\bullet\) Path-based versioning (/v1/, /v2/); per-BU subscription keys for chargeback
- \(\bullet\) Throttling: 100 req/min per user, 1000 req/min per BU
- \(\bullet\) Application Insights integration for request tracing

[Subsection: **Authentication:**]
- \(\bullet\) GET /api/v1/auth/guide -- Public integration guide (tenant, client IDs, flows)
- \(\bullet\) POST /api/v1/auth/login -- Validate Bearer token; return user context (delegated + app-only)
- \(\bullet\) GET /api/v1/auth/me -- Authenticated user profile from JWT

[Subsection: **LLM:**]
- \(\bullet\) GET /api/v1/llm/models -- List registered models (OpenAI-compatible format)
- \(\bullet\) POST /api/v1/llm/chat/completions -- Chat completion via LLM Farm; supports stream:true (SSE)

[Subsection: **Translation:**]
- \(\bullet\) POST /api/v1/translate/{full_path:path} -- Proxy to Azure Document Translation; Langfuse traced

[Subsection: **Secrets Management (Key Vault):**]
- \(\bullet\) Stores connection strings, Redis keys, API keys, TLS certificates
- \(\bullet\) Diagnostic logging to Log Analytics; auto-rotation every 90 days (production)
```

---

## CHUNK 11 | List Block
- **Page:** 7
- **Section:** 10Data design
- **Subsections Included:** ['10.1 Database (applicable if Database Design involved)', '**Azure Cosmos DB (NoSQL):**', '**Azure Database for PostgreSQL with pgvector:**', '**Azure Blob Storage:**', '**Azure Cache for Redis:**', '**Azure AI Search:**', '**UseCaseCatalog schema (PGSQL):**', '10.2 Data structure (data types, arrays, and structures)', '**UserInfoResponse (/auth/login, /auth/me):**']
- **Size:** 1666 characters

```text
[Subsection: 10.1 Database (applicable if Database Design involved)]
The platform uses a polyglot persistence strategy. Each store is selected for its data access pattern:

[Subsection: **Azure Cosmos DB (NoSQL):**]
User profiles, Knowledge Base metadata, chat history. Chosen for flexible schema, global distribution, and low-latency point reads.

[Subsection: **Azure Database for PostgreSQL with pgvector:**]
Vector embeddings for semantic search/RAG. Langfuse persistent logging. Chosen for pgvector extension support and relational query capability.

[Subsection: **Azure Blob Storage:**]
Uploaded documents, hourly Langfuse trace exports. Chosen for cost-effective unstructured data storage.

[Subsection: **Azure Cache for Redis:**]
Session store (session:{sessionId} → tokenRef, accessibleIds[], TTL) and catalog cache (catalog:{userId}, 600s TTL). Chosen for sub-millisecond latency.

[Subsection: **Azure AI Search:**]
Knowledge base search index. Chosen for integrated vector + keyword hybrid search.

[Subsection: **UseCaseCatalog schema (PGSQL):**]
- \(\bullet\) id (INT PK) -- unique identifier
- \(\bullet\) name (VARCHAR) -- display name
- \(\bullet\) category (VARCHAR) -- grouping
- \(\bullet\) configured_roles (JSON) -- roles granting access
- \(\bullet\) message (TEXT) -- denial guidance
- \(\bullet\) environment (TEXT) -- Dev / QA / Prod
- \(\bullet\) pricing_model (TEXT) -- Free / Paid

[Subsection: 10.2 Data structure (data types, arrays, and structures)]
Principal data contracts exchanged across service boundaries:

[Subsection: **UserInfoResponse (/auth/login, /auth/me):**]
{ oid, name, email, roles[], scopes, token_type, claims{} }
```

---
