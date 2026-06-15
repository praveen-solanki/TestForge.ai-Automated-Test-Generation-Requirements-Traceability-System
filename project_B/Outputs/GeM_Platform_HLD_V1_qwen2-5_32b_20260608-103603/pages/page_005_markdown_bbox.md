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
