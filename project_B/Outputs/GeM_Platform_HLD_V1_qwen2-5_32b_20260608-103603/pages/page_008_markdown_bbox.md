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
