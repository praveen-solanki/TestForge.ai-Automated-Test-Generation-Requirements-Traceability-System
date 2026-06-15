# Project A Analysis Report

## 1. DIRECTORY STRUCTURE
```text
project_A/
├── AST_only.py             # Advanced Tree-sitter AST generator
├── ast_service.py          # Flask API entry point
├── Auto_test_extractor.py   # Script to extract tests from directory
├── Dockerfile              # Container definition for deployment
├── get_diff.py             # AST diffing logic
├── impact_analysis_when_changes.py # Call graph and reachability analysis
├── json2graph.py           # Graphviz conversion for impact results
├── local_to_n8n.py         # Webhook pusher to n8n
├── REQ_style_doc.txt       # Sample requirement document
├── requirement_doc.txt     # List of functional requirements
├── rtm_bge.py              # Embedding-based RTM helper
├── rtm_generator.py        # RTM generation pipeline
└── test.txt                # Sample code for analysis
```
- **Entry Points**:
    - `ast_service.py`: Main Flask application (port 8000).
    - `AST_only.py`: CLI tool for AST generation.
    - `rtm_generator.py`: CLI tool for RTM mapping.

## 2. DEPENDENCIES
- **Specified in Dockerfile**:
    - `fastapi`, `uvicorn`, `tree-sitter`, `tree-sitter-languages`.
- **Imported/Used in Code**:
    - `flask`: Used as the web framework in `ast_service.py` (contradicts Dockerfile's `fastapi`).
    - `tree-sitter`, `tree-sitter-languages`: Core AST parsing.
    - `networkx`: Graph construction and impact analysis (`impact_analysis_when_changes.py`).
    - `numpy`, `sklearn`: Cosine similarity for RTM (`rtm_generator.py`, `ast_service.py`).
    - `sentence_transformers`: Used for embeddings in `rtm_generator.py` (though partially commented).
    - `requests`: Webhook communication in `local_to_n8n.py`.
    - `pathlib`, `json`, `subprocess`, `os`, `sys`, `re`, `hashlib`.

## 3. CORE MODULES / FILES
- **`ast_service.py`**:
    - `@app.route('/diff')`: Orchestrates AST generation and diffing via `subprocess`.
    - `@app.route('/impact')`: Performs impact analysis for changed functions.
    - `@app.route('/rtm')`: Maps requirements to tests.
- **`AST_only.py`**:
    - `ast_to_json(node, src_bytes, ...)`: Recursive tree-sitter node to JSON converter.
    - `extract_extras(node, src_bytes, node_type)`: Extracts metadata (parameters, docstrings, classes).
    - `extract_summary(ast_root, src_bytes)`: High-level overview of symbols.
- **`get_diff.py`**:
    - `index_ast(node, path)`: Flattens AST into a path-based index.
    - `diff_ast(old_ast, new_ast)`: Identifies added/removed/modified nodes.
- **`impact_analysis_when_changes.py`**:
    - `build_call_graph(functions)`: Constructs a `networkx.DiGraph` of function calls.
    - `analyze_impact(call_graph, changed_fn)`: Finds all callers affected by a change using reachability.
- **`rtm_generator.py`**:
    - `TestExtractor(ast.NodeVisitor)`: Extracts semantic features from test code using standard `ast` module.
    - `generate_rtm(req_file, test_root)`: Matches requirements to tests using embeddings and cosine similarity.

## 4. DATA FLOW
- **AST Pipeline**: `Python Source File` → `AST_only.py` → `Enriched AST JSON`.
- **Diff Pipeline**: `Old AST JSON` + `New AST JSON` → `get_diff.py` → `Diff Summary JSON` (added/removed/modified).
- **Impact Pipeline**: `Source File` + `Changed Function Name` → `impact_analysis_when_changes.py` → `Impact Report JSON` (affected callers + confidence).
- **RTM Pipeline**: `REQ_style_doc.txt` + `Test Directory` → `rtm_generator.py` → `RTM Mapping JSON` (Requirement -> Tests).
- **External Services**:
    - `Ollama` (local): `http://localhost:11434/api/embed` (used for `bge-large` embeddings).
    - `n8n` (local): `http://localhost:5678/webhook-test/local_n8n`.

## 5. DATA SCHEMAS
- **AST JSON (`_ast.json`)**:
    - `stats`: `{total_lines, import_count, class_count, function_count, total_methods}`.
    - `summary`: `{imports: [], classes: [{name, bases, methods, ...}], functions: [...]}`.
    - `ast`: Recursive nodes with `{type, tag, start_line, end_line, text, full_text, children: []}`.
- **Impact Report**:
    - `nodes`: List of function names.
    - `edges`: `[{from, to, type: "CALLS"}]`.
    - `impact`: `{caller: [{path: [], hops, confidence}]}`.

## 6. CONFIGURATION
- **Hardcoded Constants in `ast_service.py`**:
    - `PYTHON`: `/home/olj3kor/praveen/rag_env/bin/python`
    - `SCRIPT_PATH`: `/home/olj3kor/praveen/N8N`
    - `PROJECT_PATH`: `/home/olj3kor/praveen/Complete_Repo/TB_Project`
- **Model Config in `rtm_generator.py`**:
    - `OLLAMA_URL`: `http://localhost:11434/api/embed`
    - `EMBED_MODEL`: `bge-large`
    - `SIM_THRESHOLD`: `0.60`

## 7. CURRENT STATE / GAPS
- **Hardcoded Paths**: The project relies heavily on absolute paths (e.g., `/home/olj3kor/praveen/...`) which likely won't work in other environments.
- **Commented Code**: `rtm_generator.py` contains large blocks of commented-out code alongside active code.
- **Inconsistent Frameworks**: `Dockerfile` installs `fastapi` but `ast_service.py` uses `flask`.
- **Dead Code**: `Auto_test_extractor.py` and `rtm_bge.py` appear to be redundant or earlier versions of functionality now in `rtm_generator.py`.

## 8. SAMPLE DATA / ARTIFACTS
- **`REQ_style_doc.txt`**: A pipe-separated list of requirements (e.g., `REQ-001 | Description`).
- **`test.txt`**: A sample Python file containing functions and classes used for testing the AST/Impact logic.
