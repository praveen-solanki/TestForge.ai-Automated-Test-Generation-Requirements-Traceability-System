# Project B Analysis Report

## 1. DIRECTORY STRUCTURE
```text
project_B/
├── app_pipeline.py             # Streamlit UI and pipeline orchestrator
├── config.py                   # Centralized configuration and constants
├── Data/                       # Input storage
│   └── uploaded/               # PDF uploads
├── Outputs/                    # Result storage (JSON/MD per run)
├── kg_ingestion_logic_stage_1.py # Structural graph builder
├── kg_llm_extraction_stage_2.py  # LLM entity/relationship extractor
├── kg_entity_resolution_stage_3.py # Entity normalization/merging
├── kg_graph_construction_stage_4.py # Graph enrichment (Mentions/Semantic)
├── kg_graph_reasoning_stage_5.py   # Semantic inference/gap bridging
├── kg_test_path_enumeration_stage_6.py # Graph traversal for test paths
├── kg_test_case_synthesis_stage_7.py # LLM-based test case generator
├── merge_stage_0_chunks.py       # Chunk deduplication/merging
└── nemotron_parse_client_vlm_enriched_stage_0.py # VLM-enriched PDF parser
```
- **Entry Points**:
    - `app_pipeline.py`: Main Streamlit application.
    - Each stage file (`stage_0` to `stage_7`) can be run independently as a script.

## 2. DEPENDENCIES
- **Imported/Used in Code**:
    - `streamlit`: Core UI framework.
    - `requests`: API communication (NIM, Ollama, vLLM).
    - `pdf2image`, `PIL (Pillow)`: PDF and image processing in Stage 0.
    - `networkx`: Graph operations in Stage 6.
    - `numpy`: Embedding similarity and clustering in Stages 5 and 7.
    - `dotenv`: Environment variable management.
    - `re`, `json`, `subprocess`, `time`, `pathlib`, `hashlib`, `concurrent.futures`.

## 3. CORE MODULES / FILES
- **`app_pipeline.py`**: Manages the multi-stage execution, progress tracking, and side-by-side comparison of results from different LLM models.
- **`config.py`**: Defines API URLs (`NVAI_URL`, `LLM_API_URL`, `OLLAMA_EMBED_URL`), model names, and thresholds (`SEMANTIC_THRESHOLD`, `PATH_CLUSTERING_THRESHOLD`).
- **`nemotron_..._stage_0.py`**: Uses NVIDIA Nemotron Parse NIM to extract markdown and bounding boxes. Uses Ollama VLMs to describe images/tables.
- **`kg_test_path_enumeration_stage_6.py`**: Traverses the Knowledge Graph from "Chunk" anchors through "MENTIONS" and "SEMANTIC" edges to find meaningful logical paths.
- **`kg_test_case_synthesis_stage_7.py`**: Clusters similar paths and uses an LLM to synthesize high-quality test cases with Steps, Expected Results, and Test Data.

## 4. DATA FLOW
- **Pipeline Stages**:
    1. `PDF` → `Stage 0 (Nemotron)` → `Raw JSON/MD`.
    2. `Raw JSON` → `Stage 0.5 (Merge)` → `Merged Chunks JSON`.
    3. `Chunks` → `Stage 1 (Ingestion)` → `Structural Graph (Sections/Chunks)`.
    4. `Chunks` → `Stage 2 (Extraction)` → `Raw Entities/Relationships`.
    5. `Extractions` → `Stage 3 (Resolution)` → `Canonical Entities`.
    6. `Graph + Entities` → `Stage 4 (Construction)` → `Enriched Graph`.
    7. `Enriched Graph` → `Stage 5 (Reasoning)` → `Inferred Semantic Edges`.
    8. `Graph` → `Stage 6 (Enumeration)` → `Logical Test Paths`.
    9. `Paths` → `Stage 7 (Synthesis)` → `Final Test Cases JSON`.
- **External Services**:
    - `NVIDIA NIM`: `http://localhost:8991/v1/chat/completions` (Stage 0).
    - `vLLM (OpenAI compatible)`: `http://localhost:8099/v1/chat/completions` (Stages 2, 3, 5, 7).
    - `Ollama`: `http://localhost:11434/api/embeddings` and `/api/generate`.

## 5. DATA SCHEMAS
- **`stage_1_graph.json`**:
    - `nodes`: `[{id, label: "Document|Section|Subsection|Chunk", properties: {title, body, page}}]`.
    - `edges`: `[{from, to, type: "CONTAINS_SECTION|HAS_SUBSECTION|CONTAINS_CHUNK"}]`.
- **`stage_7_test_cases.json`**:
    - List of objects: `{TC ID, Module, Sub-Module, Test Scenario, Pre-conditions, Test Steps, Expected Result, Test Data}`.

## 6. CONFIGURATION
- **Centralized in `config.py`**:
    - `LLM_API_URL`: `http://localhost:8099/v1/chat/completions`
    - `OLLAMA_EMBED_URL`: `http://localhost:11434/api/embeddings`
    - `SEMANTIC_THRESHOLD`: `0.65`
    - `PATH_CLUSTERING_THRESHOLD`: `0.80`

## 7. CURRENT STATE / GAPS
- **No requirements.txt**: The project lacks a formal dependency list.
- **Implicit Dependencies**: Depends on several local services (vLLM, Ollama, NIM) being active on specific ports.
- **Inconsistent Naming**: Some stages use `model_name` while others use `MODEL_NAME` as an override in `app_pipeline.py`.

## 8. SAMPLE DATA / ARTIFACTS
- **`GeM_Platform_HLD_V1_.../`**: Contains a full run of the pipeline, including `_page_images` and `_raw_nemotron_output`.
- **`stage_7_test_cases.json`**: Sample output shows highly structured test cases derived from HLD content.
