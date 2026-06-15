import os

# Base directory for the optimized pipeline
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Output and Data Directories
OUTPUT_BASE_DIR = os.path.join(BASE_DIR, "Outputs")
UPLOAD_DIR = os.path.join(BASE_DIR, "Data/uploaded")

# Ensure directories exist
os.makedirs(OUTPUT_BASE_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Standard Filenames for Stages
STAGE_0_JSON = "stage_0_markdown_bbox.json"
STAGE_0_MD = "stage_0_markdown_bbox.md"
STAGE_0_STUBS = "stage_0_visual_stubs.json"
STAGE_0_VIZ = "stage_0_chunks_viz.md"

STAGE_05_JSON = "stage_0_merged_chunks.json"
STAGE_05_VIZ = "stage_0_merged_chunks_viz.md"

STAGE_1_GRAPH = "stage_1_graph.json"

STAGE_2_EXTRACTIONS = "stage_2_raw_extractions.json"

STAGE_3_CANONICAL = "stage_3_canonical_entities.json"
STAGE_3_RESOLVED = "stage_3_resolved_extractions.json"

STAGE_4_ENRICHED = "stage_4_enriched_graph.json"
STAGE_4_REPORT = "stage_4_build_report.json"

STAGE_5_REPORT = "stage_5_reasoning_report.json"

STAGE_6_PATHS = "stage_6_test_paths.json"
STAGE_6_REPORT = "stage_6_enumeration_report.json"

STAGE_7_CASES = "stage_7_test_cases.json"
STAGE_7_REPORT = "stage_7_synthesis_report.json"

# Helper function to get full paths for a specific run
def get_run_paths(doc_run_name):
    run_dir = os.path.join(OUTPUT_BASE_DIR, doc_run_name)
    os.makedirs(run_dir, exist_ok=True)
    return {
        "run_dir": run_dir,
        "stage_0_json": os.path.join(run_dir, STAGE_0_JSON),
        "stage_05_json": os.path.join(run_dir, STAGE_05_JSON),
        "stage_05_viz": os.path.join(run_dir, STAGE_05_VIZ),
        "stage_1_graph": os.path.join(run_dir, STAGE_1_GRAPH),
        "stage_2_extractions": os.path.join(run_dir, STAGE_2_EXTRACTIONS),
        "stage_3_canonical": os.path.join(run_dir, STAGE_3_CANONICAL),
        "stage_3_resolved": os.path.join(run_dir, STAGE_3_RESOLVED),
        "stage_4_enriched": os.path.join(run_dir, STAGE_4_ENRICHED),
        "stage_4_report": os.path.join(run_dir, STAGE_4_REPORT),
        "stage_5_report": os.path.join(run_dir, STAGE_5_REPORT),
        "stage_6_paths": os.path.join(run_dir, STAGE_6_PATHS),
        "stage_6_report": os.path.join(run_dir, STAGE_6_REPORT),
        "stage_7_cases": os.path.join(run_dir, STAGE_7_CASES),
        "stage_7_report": os.path.join(run_dir, STAGE_7_REPORT)
    }

# ---------------------------------------------------------
# LLM Routing Configuration
# ---------------------------------------------------------
# Local vLLM Configuration (OpenAI compatible)
LLM_API_URL = "http://localhost:8099/v1/chat/completions"
OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"

DEFAULT_LLM_MODEL = "Qwen/Qwen2.5-72B-Instruct-AWQ"
ENTITY_RESOLUTION_MODEL = "Qwen/Qwen2.5-72B-Instruct-AWQ"

EMBEDDING_MODEL = "nomic-embed-text" # Always uses Ollama

# Parallelism
PARALLEL_WORKERS = 32

# ---------------------------------------------------------

# Pruning Threshold (0.0 to 1.0)
# Only pairs with semantic similarity > this value will be sent to the LLM
SEMANTIC_THRESHOLD = 0.65

# Path Clustering Threshold (0.0 to 1.0)
# Paths with similarity > this value will be merged into a single test case
PATH_CLUSTERING_THRESHOLD = 0.80

# Stage 0 (Nemotron)
NVAI_URL = "http://localhost:8991/v1/chat/completions"
NEMOTRON_TOOLS = ["markdown_bbox"]

# Stage 0.5 (Merging)
DEFAULT_MERGE_SIZE = 1024

# Stage 6 (Path Enumeration)
SEMANTIC_EDGES = {
    "MENTIONS", "BELONGS_TO", "ENABLES", "HOSTS", "DEPENDS_ON", 
    "ENFORCES", "IMPLEMENTS", "CO_OCCURS_WITH", "BELONGS_TO_LAYER",
    "TABULATES", "ENUMERATES"
}
STRUCTURAL_EDGES = {"CONTAINS_CHUNK", "HAS_SUBSECTION", "CONTAINS_SECTION"}
STRUCTURAL_LABELS = {"Section", "Subsection", "Chunk", "Document"}

# Stage 7 (Synthesis)
CHECKPOINT_INTERVAL = 20
