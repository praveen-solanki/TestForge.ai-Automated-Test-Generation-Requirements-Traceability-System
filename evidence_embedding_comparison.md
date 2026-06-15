# Embedding Model Comparison (Project A vs Project B)

## Project A: Embedding Configuration
- **Endpoint URL**: `http://localhost:11434/api/embed`
- **HTTP Method**: `POST`
- **Payload Structure**: `{"model": "bge-large", "input": [text]}`
- **Model Name**: `bge-large`
- **Response Shape**: `{"embeddings": [[...]]}`
- **Source**: `project_A/rtm_generator.py` (referenced by `ast_service.py`)

## Project B: Embedding Configuration
- **Endpoint URL**: `http://localhost:11434/api/embeddings`
- **HTTP Method**: `POST`
- **Payload Structure**: `{"model": "nomic-embed-text", "prompt": text}`
- **Model Name**: `nomic-embed-text`
- **Response Shape**: `{"embedding": [...]}`
- **Source**: `project_B/config.py`, `project_B/kg_graph_reasoning_stage_5.py`

## Comparison Analysis
The embedding implementations are **INCONSISTENT** and would fail if swapped without modification:

| Feature | Project A | Project B | Match? |
|---------|-----------|-----------|--------|
| **Endpoint Path** | `/api/embed` | `/api/embeddings` | **NO** |
| **Model Name** | `bge-large` | `nomic-embed-text` | **NO** |
| **Request Payload Key** | `input` (expects list) | `prompt` (expects string) | **NO** |
| **Response Payload Key**| `embeddings` (returns list) | `embedding` (returns list) | **NO** |

**Note**: Project A also contains a legacy/experimental file `rtm_bge.py` that uses the `sentence_transformers` library directly (`BAAI/bge-base-en-v1.5`) rather than an API call, but the active service logic in `ast_service.py` depends on the `rtm_generator.py` implementation.
