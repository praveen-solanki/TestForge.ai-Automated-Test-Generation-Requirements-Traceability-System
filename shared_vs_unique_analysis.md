# Shared vs Unique Analysis (Project A & Project B)

## 1. OVERLAPPING DEPENDENCIES
Both projects utilize the following libraries, indicating common technical foundations:
- **`networkx`**: Used by both for graph construction and analysis.
    - Project A: `impact_analysis_when_changes.py` (Call graph reachability).
    - Project B: `kg_test_path_enumeration_stage_6.py` (KG path traversal).
- **`numpy` & `sklearn`**: Used by both for similarity calculations.
    - Project A: `rtm_generator.py` (Embedding similarity for RTM).
    - Project B: `kg_graph_reasoning_stage_5.py` (Semantic clustering).
- **`requests`**: Used by both for API/Webhook communication.
    - Project A: `local_to_n8n.py` (Webhook push).
    - Project B: All LLM-heavy stages (NIM, vLLM, Ollama).
- **`json`, `os`, `pathlib`, `subprocess`**: Standard Python libraries used extensively in both for pipeline orchestration.

## 2. OVERLAPPING FUNCTIONALITY
- **Graph-Based Analysis**: Both projects model information as graphs (call graphs vs. knowledge graphs) and perform traversal/analysis on these structures.
- **Semantic Mapping**: Both projects use embeddings and cosine similarity to map related concepts (Requirements to Tests in A; Entity Resolution and Path Clustering in B).
- **LLM/Embedding Integration**: Both projects integrate with local LLM/Embedding services (Ollama/vLLM) to perform reasoning or text analysis.
- **Subprocess Orchestration**: Both projects use a main orchestrator (`ast_service.py` vs `app_pipeline.py`) that calls various scripts/stages via `subprocess` or direct imports.

## 3. DATA FORMATS & SCHEMAS
- **JSON Graphs**: Both projects produce JSON-based graph exports with `nodes` and `edges` lists.
    - Project A (`impact`): Focused on function call relationships.
    - Project B (`graph`): Focused on document structure and extracted entity relationships.
- **Path-Based Analysis**:
    - Project A: `path` in impact analysis (Caller -> ... -> Changed Fn).
    - Project B: `path` in test enumeration (Chunk -> ... -> Entity).

## 4. EXTERNAL SERVICES & MODELS
- **Shared**:
    - **Ollama**: Both projects target `http://localhost:11434` for embeddings.
- **Unique to Project A**:
    - **n8n**: Webhook target at `http://localhost:5678`.
- **Unique to Project B**:
    - **NVIDIA NIM**: Target at `http://localhost:8991` for PDF parsing.
    - **vLLM**: Target at `http://localhost:8099` for high-parameter LLM reasoning.

## 5. CONFIGURATION & COLLISIONS
- **Port Collisions**:
    - Project A (`ast_service.py`) runs on port **8000**.
    - Project B (`app_pipeline.py`) runs on port **8501** (default Streamlit).
- **Service Dependency Collisions**:
    - Both projects expect Ollama on port **11434**.
- **Naming Conventions**:
    - Project A uses lower_snake_case for most files but CamelCase for some (e.g., `Auto_test_extractor.py`).
    - Project B follows a consistent `kg_stage_X_...py` naming convention.
- **Environment**:
    - Project A hardcodes absolute paths in its source code, making it less portable than Project B, which uses a centralized `config.py` and relative paths.
