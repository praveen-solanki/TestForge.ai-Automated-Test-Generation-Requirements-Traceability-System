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
