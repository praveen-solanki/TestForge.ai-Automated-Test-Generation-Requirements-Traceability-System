# Unified Knowledge Graph (UKG) - Frontend & Backend

This directory contains the full-stack web interface for the Unified Knowledge Graph project, allowing users to explore requirements coverage, perform impact analysis, and query the graph using natural language.

## How to Start the Backend
Start the FastAPI server on port 9555 using the following command from the project root:
```bash
./start_ukg.sh
```
*(Or manually run `bash unified_kg/api/start.sh`)*

## How to Start the Frontend
Start the React/Vite frontend on port 3000 using the following command:
```bash
bash unified_kg/frontend/start.sh
```

## Screen Overview
- **Dashboard (`/`):** High-level metrics, charts, and pipeline execution controls.
- **Graph Explorer (`/graph`):** 3D visualization of the Neo4j graph nodes and edges with filtering and property inspection.
- **Query Agent (`/query`):** Conversational Natural Language interface to query the architecture (generates Cypher queries).
- **Impact Analysis (`/impact`):** Trace how modifying a specific function impacts downstream requirements and business logic.
- **Reports (`/reports`):** Detailed tabular views of Ghost Nodes (unimplemented features) and Semantic Drift.

## Dealing with Offline Services
- **Neo4j Offline:** A red banner will appear at the top of the screen. Graph Explorer and most queries will fail gracefully. Start Neo4j using the provided Docker command.
- **vLLM Offline:** The Query Agent and Test Stub generation will not work. A warning dot will show "error" in the top bar.
- **Ollama Offline:** Embedding generation will fail. A warning dot will show "error" in the top bar.

## Known Limitations
- Generating Test Stubs from the Reports screen calls an API endpoint but the generated text is returned in the API payload without a full modal viewer currently implemented in the frontend due to time constraints.
- Section filtering in Graph Explorer does a simplified 1-2 hop traversal rather than a deep cluster boundary mapping.
