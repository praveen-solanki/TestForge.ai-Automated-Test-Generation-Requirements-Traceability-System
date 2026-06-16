# Unified Knowledge Graph (UKG)

![Req Coverage](unified_kg/outputs/coverage_badge.svg)

The Unified Knowledge Graph (UKG) is an advanced architectural intelligence system designed to bridge the "Traceability Gap" in software engineering. It automatically maps high-level technical specifications (PDF) to low-level implementation details (Python Code) using a graph-based approach powered by LLMs and vector embeddings.

## Getting Started

### 1. Install Dependencies
Ensure Neo4j, vLLM, and Ollama are running. Install Python and Node.js dependencies:
```bash
pip install -r unified_kg/requirements.txt
cd unified_kg/frontend/ukg-ui && npm install
```

### 2. Start the Backend API
```bash
./unified_kg/api/start.sh
```

### 3. Start the Frontend UI
```bash
./unified_kg/frontend/start.sh
```

Alternatively, start everything at once:
```bash
./start_ukg.sh
```
Then navigate to `http://localhost:3000`.

## Tech Stack

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Backend API** | FastAPI (Python) | Connects to Neo4j and provides endpoints for the UI. |
| **Frontend UI** | React + Vite + TypeScript | 3D Graph visualization, Impact Analysis, and Dashboard. |
| **Database** | Neo4j | Stores nodes (Functions, Requirements) and edges (IMPLEMENTS). |
| **LLM Engine** | vLLM (Qwen 2.5 72B) | High-level reasoning, entity extraction, relation classification. |
| **Embeddings** | Ollama (Nomic-Embed) | Generates vector representations for similarity and drift. |
| **AST Parsing** | tree-sitter-python | Extracts code structure, signatures, and body text. |
| **Visualization** | react-force-graph | Renders the complex node/edge network in 3D. |

## Screens Overview

### Dashboard (`/`)
High-level metrics, implementation progress charts, and pipeline execution controls. Shows ghost node counts and test coverage.

### Graph Explorer (`/graph`)
3D visualization of the Neo4j graph nodes and edges. Click on any node to inspect its properties and relationships.

### Query Agent (`/query`)
Conversational Natural Language interface. Ask questions like "Which requirements have no implementing code?" and it will generate Cypher queries to answer them.

### Impact Analysis (`/impact`)
Enter a function name (e.g., `parse_pipeline`) to see which business requirements are affected by a code change, and the associated risk level.

### Reports (`/reports`)
Tabular data views for **Ghost Nodes** (unimplemented features) and **Semantic Drift** (when code diverges from the specification).
