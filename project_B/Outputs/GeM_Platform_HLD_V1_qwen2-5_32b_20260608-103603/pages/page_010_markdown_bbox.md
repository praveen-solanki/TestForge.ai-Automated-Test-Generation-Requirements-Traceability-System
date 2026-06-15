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
