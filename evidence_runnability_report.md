# Path Resolution and Runnability Report

## Project A: Hardcoded Absolute Paths
The following absolute paths were found in `project_A/ast_service.py`. None of these exist on the current system.

| File:Line | Hardcoded Path | Exists? |
|-----------|----------------|---------|
| `ast_service.py:13` | `/home/olj3kor/praveen/rag_env/bin/python` | **NO** |
| `ast_service.py:14` | `/home/olj3kor/praveen/N8N` | **NO** |
| `ast_service.py:15` | `/home/olj3kor/praveen/Complete_Repo/TB_Project` | **NO** |

**Runnability Status**: **NOT RUNNABLE**.
- Project A will fail immediately because it cannot find the specified Python interpreter.
- Even if fixed, it will fail during execution because the script and data paths (`N8N`, `TB_Project`) do not exist.

## Project B: Path Resolution
- **Configuration**: Uses `os.path.abspath(__file__)` to derive `BASE_DIR`.
- **Outputs**: All outputs are written relative to the project root (`./Outputs`).
- **Runnability Status**: **RUNNABLE**. The project can be executed from `~/code_kg/project_B` as the current working directory without modification.

## System Port Audit
Current status of relevant ports:

| Port | Service | Status | Note |
|------|---------|--------|------|
| **8000** | Project A (Docker default) | **LISTEN** | Active on system. |
| **8001** | Project A (Flask default) | **CLOSED** | Not listening. |
| **8501** | Project B (Streamlit) | **LISTEN** | Active on system. |
| **11434**| Ollama | **LISTEN** | Active on system. |
| **8099** | vLLM / LLM API | **LISTEN** | Active on system. |
| **8991** | NVIDIA NIM | **CLOSED** | Not found. |
| **5678** | n8n Webhook | **CLOSED** | Not found. |

**Observation**: While Project A's source code expects port 8001, port 8000 is listening. This may indicate a discrepancy between the codebase and the currently running environment (possibly a Docker container is running an older version).
