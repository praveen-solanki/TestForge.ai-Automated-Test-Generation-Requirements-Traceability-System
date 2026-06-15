import os

# External Services
OLLAMA_URL = "http://localhost:11434/api/embeddings"
OLLAMA_MODEL = "nomic-embed-text"

VLLM_URL = "http://localhost:8099/v1/chat/completions"
VLLM_MODEL = "Qwen/Qwen2.5-72B-Instruct-AWQ"

NIM_URL = "http://localhost:8991"

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "admin123"

N8N_WEBHOOK_URL = "http://localhost:5678/webhook/unified-kg"

# Thresholds
SEMANTIC_THRESHOLD = 0.65
PATH_CLUSTERING_THRESHOLD = 0.80
EMBEDDING_SIMILARITY_THRESHOLD = 0.72
IDENTITY_GROUNDING_THRESHOLD = 0.88   # above this = identity IMPLEMENTS edge
SIMILARITY_GROUNDING_THRESHOLD = 0.65  # above this = similarity IMPLEMENTS edge

# Impact Analysis
HOP_DECAY_BASE = 0.9
MAX_TRAVERSAL_DEPTH = 6

# Pipeline config
CHUNK_MAX_CHARS = 1024
CHANGE_SIGNIFICANCE_THRESHOLD = 0.40

# Project Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
STAGE0_RAW = os.path.join(OUTPUT_DIR, "stage0_raw.json")
STAGE0B_CHUNKS = os.path.join(OUTPUT_DIR, "stage0b_chunks.json")
