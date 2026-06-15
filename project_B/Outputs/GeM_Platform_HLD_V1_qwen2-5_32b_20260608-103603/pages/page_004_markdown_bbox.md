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
