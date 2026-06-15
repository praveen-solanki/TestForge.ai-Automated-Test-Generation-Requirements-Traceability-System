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
