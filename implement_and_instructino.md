# Unified Code-Spec-Test Knowledge Graph — Complete Implementation Master Document

## Permissions and Operating Rules

You have full autonomous permission to read, write, create, delete, and execute anything
within the current working directory and its subdirectories. Do not ask for confirmation
on individual file writes, directory creations, package installs, script executions, or
any other action that stays within the project directory.

You are prohibited from:
- Modifying, deleting, or overwriting anything outside the project working directory
- Touching the original project_A or project_B source directories in any way
- Running system-level commands that affect global OS state (no apt-get, no pip install
  --system, no changes to /etc, no crontab edits outside the project dir, no firewall
  changes, no user management)
- Making any network requests other than to the localhost services defined in this document

All work goes inside a single new directory called `unified_kg` created at the same level
as project_A and project_B. Every file, every config, every script, every output lives
inside `unified_kg`. Nothing leaves that directory.

After completing all implementation, you must perform a full self-review pass: read every
file you created with fresh eyes, identify bugs, broken imports, missing error handling,
schema inconsistencies, and logic errors, then fix them all without being asked. The
self-review is mandatory, not optional.

---

## What This Project Is

A unified system that merges two existing projects into one pipeline. The result connects
source code, specification documents (HLD/PDFs), and test cases into a single knowledge
graph that can answer: "if I change this function, which requirements and sections of the
spec does it affect, and which tests must re-run?" It also detects phantom requirements
(documented but never implemented), drift (implemented differently from what the spec
says), and generates test stubs for untested requirements.

Project B is the chassis. It is a fully working 8-stage pipeline that processes PDF/HLD
documents into a knowledge graph. It runs today. Keep all of its logic intact; only
modify Stage 3 as described below.

Project A is the donor. Most of it is broken or dead code. Three files contain logic
worth salvaging: the AST extractor, the call graph impact analyzer, and the AST differ.
Do not run or import any other file from project_A.

Everything new — the Code Track stages, the Bridge stage, Neo4j integration, the Ghost
Node detector, the git hook, the delivery layer — gets written fresh inside `unified_kg`.

---

## Directory Structure to Create

```
unified_kg/
├── config.py
├── requirements.txt
├── app_pipeline.py              # orchestrator (Streamlit)
├── neo4j_driver.py              # single Neo4j connection wrapper
├── schema_init.cypher           # Neo4j schema: constraints + indexes
│
├── track1/                      # Document/Spec track (adapted from project_B)
│   ├── stage0_ingest.py
│   ├── stage0b_merge.py
│   ├── stage1_structural.py
│   ├── stage2_extract.py
│   ├── stage3_canonicalize.py   # MODIFIED: receives code vocab input
│   ├── stage4_enrich.py
│   └── stage5_gap_bridge.py
│
├── track2/                      # Code track (new, built from project_A logic)
│   ├── stage_a_ast.py
│   ├── stage_b_callgraph.py
│   ├── stage_c_summaries.py
│   └── stage_d_incremental.py
│
├── bridge/
│   └── stage_bridge.py          # similarity-only IMPLEMENTS edges
│
├── outputs/
│   ├── ghost_node_report.py     # phantom requirement detector
│   ├── impact_report.py         # spec-aware impact analysis
│   ├── drift_report.py          # drift detection
│   ├── test_stub_generator.py   # test stub synthesis
│   └── n8n_delivery.py          # webhook delivery (adapted from local_to_n8n.py)
│
├── hooks/
│   └── pre-commit               # git hook script
│
└── tests/
    ├── test_track2.py
    ├── test_bridge.py
    └── test_outputs.py
```

---

## External Services (Do Not Install or Start These — Only Connect To Them)

| Service        | Host        | Port  | What It Does                                      |
|----------------|-------------|-------|---------------------------------------------------|
| Ollama         | localhost   | 11434 | Embedding model. Endpoint: /api/embeddings        |
| vLLM           | localhost   | 8099  | LLM inference (Qwen 2.5). Endpoint: /v1/chat/completions |
| NVIDIA NIM     | localhost   | 8991  | Nemotron Parse for PDF→structured blocks          |
| Neo4j          | localhost   | 7687  | Graph database (Bolt protocol)                    |
| n8n            | localhost   | 5678  | Webhook delivery                                  |

Every service call must have a connection check at startup that prints a clear error and
exits gracefully if the service is not reachable. Never let a missing service cause a
cryptic traceback mid-pipeline.

---

## config.py — Complete Configuration

One file, one source of truth. Every hardcoded value in the entire project must come from
here. No other file may contain a URL, port, model name, threshold, or path literal.

Required configuration values:

```
OLLAMA_URL = "http://localhost:11434/api/embeddings"
OLLAMA_MODEL = "nomic-embed-text"

VLLM_URL = "http://localhost:8099/v1/chat/completions"
VLLM_MODEL = "qwen2.5"  # verify actual model name against the running vLLM instance

NIM_URL = "http://localhost:8991"

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "unified_kg"   # change this to whatever is set during Neo4j install

N8N_WEBHOOK_URL = "http://localhost:5678/webhook/unified-kg"

SEMANTIC_THRESHOLD = 0.65
PATH_CLUSTERING_THRESHOLD = 0.80
EMBEDDING_SIMILARITY_THRESHOLD = 0.72
IDENTITY_GROUNDING_THRESHOLD = 0.88   # above this = identity IMPLEMENTS edge
SIMILARITY_GROUNDING_THRESHOLD = 0.65  # above this = similarity IMPLEMENTS edge

HOP_DECAY_BASE = 0.9   # confidence at hop 1; hop N confidence = HOP_DECAY_BASE^N
MAX_TRAVERSAL_DEPTH = 6

CHUNK_MAX_CHARS = 1024
CHANGE_SIGNIFICANCE_THRESHOLD = 0.40  # fraction of module functions changed → triggers Stage2+ re-run
```

---

## Neo4j Setup

### schema_init.cypher

This file must be run once against Neo4j before the pipeline runs. It creates all
constraints and indexes. The neo4j_driver.py must call this on first connection if the
constraints do not already exist.

Constraints and indexes to create:

```cypher
CREATE CONSTRAINT IF NOT EXISTS FOR (d:Document) REQUIRE d.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (f:File) REQUIRE f.path IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (fn:Function) REQUIRE fn.lineage_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (r:Requirement) REQUIRE r.req_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (tc:TestCase) REQUIRE tc.test_id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE;

CREATE INDEX IF NOT EXISTS FOR (fn:Function) ON (fn.name);
CREATE INDEX IF NOT EXISTS FOR (fn:Function) ON (fn.file);
CREATE INDEX IF NOT EXISTS FOR (r:Requirement) ON (r.source);
CREATE INDEX IF NOT EXISTS FOR (r:Requirement) ON (r.grounded);
CREATE INDEX IF NOT EXISTS FOR (e:Entity) ON (e.category);
CREATE INDEX IF NOT EXISTS FOR (s:Section) ON (s.title);
CREATE INDEX IF NOT EXISTS FOR (c:Chunk) ON (c.page);
```

### neo4j_driver.py

A single module that the entire project imports for graph access.

Must provide:
- A connection singleton that opens once and reuses across all stages
- `run_query(cypher, params={})` — executes a Cypher query, returns list of records
- `upsert_node(label, match_props, set_props)` — merge node by identity, set all other properties
- `upsert_edge(from_id, to_id, edge_type, props={})` — merge edge between two node IDs with properties
- `run_schema_init()` — reads schema_init.cypher and executes it if constraints don't exist
- Connection health check: if Neo4j is unreachable, print the exact error, print the
  Neo4j install command, and exit with code 1

---

## The Complete Node Schema

Every node written to Neo4j must strictly follow this schema. No additional properties
may be added without updating this document first.

### Document
```
id:         "doc:{name}"
label:      Document
name:       string
version:    string
hash:       string (SHA-256 of file content)
```

### Section
```
id:         "sec:{doc_name}:{order}"
label:      Section
title:      string
order:      int
level:      int   (1=top, 2=subsection, etc.)
doc_name:   string (back-reference)
```

### Chunk
```
id:         "chunk:{doc_name}:{page}:{index}"
label:      Chunk
body:       string
page:       int
vlm_summary: string (from Qwen3-VL enrichment, may be empty string if not enriched)
breadcrumb: string (Section title chain, e.g. "1 Introduction > 1.2 Scope")
```

### Requirement
```
id:             "req:{req_id}"
label:          Requirement
req_id:         string (e.g. "REQ-001")
description:    string
priority:       string ("High" | "Medium" | "Low")
source:         string ("extracted" | "manual")
grounded:       bool   (true if an identity IMPLEMENTS edge exists to this node)
baseline_embedding: list[float]  (stored at creation time for drift detection)
```

### File
```
id:             "file:{path}"
label:          File
path:           string (relative to repo root)
commit_sha:     string
last_modified:  string (ISO timestamp)
hash:           string (SHA-256 of file content)
```

### Function
```
id:             "fn:{file_path}::{name}"
label:          Function
name:           string
signature:      string
docstring:      string
lineage_id:     string (SHA-256 of function body stripped of comments and whitespace)
previous_names: list[string]
file:           string (path, back-reference)
line_start:     int
line_end:       int
llm_summary:    string (from C-Stage C, may be empty string initially)
baseline_embedding: list[float] (stored when IMPLEMENTS edge is first created)
```

### Entity
```
id:         "entity:{canonical_name}"
label:      Entity
name:       string (canonical form)
aliases:    list[string]
category:   string (e.g. "service", "protocol", "concept", "component")
code_grounded: bool (true if this entity was matched to a code identifier in Stage 3)
```

### TestCase
```
id:         "test:{test_id}"
label:      TestCase
test_id:    string
source:     string ("code" | "spec")
status:     string ("NOT_RUN" | "PASS" | "FAIL" | "SKIP")
module:     string
scenario:   string
steps:      string
expected:   string
```

---

## The Complete Edge Schema

### PART_OF
```
from:   Section
to:     Document
props:  (none)
```

### CONTAINS_SECTION
```
from:   Document
to:     Section
props:  (none)
```

### HAS_SUBSECTION
```
from:   Section
to:     Section
props:  order: int
```

### CONTAINS_CHUNK
```
from:   Section
to:     Chunk
props:  (none)
```

### MENTIONS
```
from:   Chunk
to:     Entity
props:  confidence: float
```

### ENFORCES
```
from:   Entity
to:     Entity
props:  confidence: float, method: string
```

### DEPENDS_ON
```
from:   Entity
to:     Entity
props:  confidence: float, method: string
```

### SEMANTIC_INFERENCE
```
from:   Entity
to:     Entity
props:  confidence: float, method: "embedding_inference"
```

### CALLS
```
from:   Function
to:     Function
props:  weight: float (default 1.0), call_type: string ("direct" | "conditional" | "dynamic")
```

### DEFINED_IN
```
from:   Function
to:     File
props:  (none)
```

### IMPLEMENTS  ← two-tier, this is critical
```
from:       Function
to:         Requirement
props:
  similarity:  float
  method:      string  ("identity" | "similarity")
  confidence:  float
  created_at:  string (ISO timestamp)
```
Identity edges are created in Stage 3 during grounded canonicalization.
Similarity edges are created in the Bridge stage for all remaining ungrounded Requirements.
When an identity edge is created, Requirement.grounded must be set to true.

### VERIFIED_BY
```
from:   Requirement
to:     TestCase
props:  coverage: float
```

### EXTRACTED_FROM
```
from:   Requirement
to:     Chunk
props:  confidence: float, method: string
```

---

## Track 1 — Document/Spec Pipeline

### stage0_ingest.py

Calls NVIDIA NIM (Nemotron Parse) on the input PDF. Sends the file via multipart POST.
Receives structured blocks with bounding boxes. Then for each block, calls Qwen3-VL via
vLLM to generate a `vlm_summary` if the block contains a figure, table, or diagram
(detected by block type in the NIM response). Plain text blocks get an empty string for
`vlm_summary`. Output is a list of raw block objects saved to `outputs/stage0_raw.json`.

Input: PDF file path.
Output: `outputs/stage0_raw.json` — list of blocks, each with type, text, page, bbox,
vlm_summary.

### stage0b_merge.py

Reads `stage0_raw.json`. Merges adjacent blocks of the same section into chunks of at
most CHUNK_MAX_CHARS characters. Deduplicates chunks with identical body text (keep
first occurrence). Assigns breadcrumb strings to each chunk based on the section
hierarchy derived from heading blocks. Output is a list of chunk objects.

Input: `outputs/stage0_raw.json`
Output: `outputs/stage0b_chunks.json`

### stage1_structural.py

Reads `stage0b_chunks.json`. Creates Document, Section, and Chunk nodes in Neo4j.
Creates CONTAINS_SECTION, HAS_SUBSECTION, CONTAINS_CHUNK edges.
Uses `upsert_node` — safe to re-run without creating duplicates.

Input: `outputs/stage0b_chunks.json`, document metadata (name, version)
Output: nodes and edges written to Neo4j

### stage2_extract.py

Reads Chunk nodes from Neo4j. For each chunk, calls vLLM with this exact task:

```
System: You are a requirements analyst. Extract all explicit and implicit requirements
from the following specification text. For each requirement return a JSON object with:
req_id (auto-generate as REQ-{3-digit-zero-padded sequential number}),
description (one sentence, active voice),
priority ("High" | "Medium" | "Low" based on language like "shall", "should", "may"),
source ("extracted").

Return ONLY a JSON array of requirement objects. No preamble, no markdown fences.
```

Also extract Entity nodes: call vLLM a second time per chunk asking it to identify named
technical concepts, services, protocols, and components. Return entity name, category,
and confidence.

THIS STAGE DOES NOT RECEIVE ANY CODE VOCABULARY INPUT. It runs purely on document text.
This is a hard requirement — Stage 2 must be independent to preserve drift detection.

Creates Requirement nodes with `grounded: false` initially.
Creates Entity nodes.
Creates MENTIONS edges (Chunk→Entity).
Creates EXTRACTED_FROM edges (Requirement→Chunk).
Stores `baseline_embedding` on each Requirement at creation time (call Ollama
nomic-embed-text on the description field, store the vector).

Input: Chunk nodes from Neo4j
Output: Requirement, Entity nodes + MENTIONS, EXTRACTED_FROM edges written to Neo4j

### stage3_canonicalize.py — MODIFIED STAGE, READ CAREFULLY

This stage does two things in sequence. First, it does standard entity canonicalization
(same as Project B). Second, it does code-vocabulary grounded canonicalization. The
second part is the modification.

**Part 1 — Standard canonicalization (unchanged from Project B logic):**
Pull all Entity nodes from Neo4j. Compute pairwise embedding similarities using
nomic-embed-text. Merge entities whose similarity exceeds SEMANTIC_THRESHOLD by keeping
the more formal/longer name as canonical and adding the other as an alias. Update the
canonical entity node's aliases list. Redirect all edges that pointed to the merged
entity to point to the canonical node.

**Part 2 — Code-vocabulary grounded canonicalization (new):**
This part runs ONLY if Track 2 has already completed through stage_c_summaries.py and
the Function nodes exist in Neo4j. If Function nodes do not exist, skip this part
entirely and log a warning.

For each Function node that has a non-empty `llm_summary`:
1. Embed the `llm_summary` using nomic-embed-text
2. For each Requirement node, compare the llm_summary embedding against the
   Requirement's `baseline_embedding`
3. If similarity >= IDENTITY_GROUNDING_THRESHOLD:
   - Create an IMPLEMENTS edge with method="identity", confidence=similarity
   - Set Requirement.grounded = true on that Requirement node
4. Also for each Entity node: compare function name + llm_summary against entity
   name + aliases using embedding similarity
5. If similarity >= IDENTITY_GROUNDING_THRESHOLD: update Entity.code_grounded = true,
   add the function's name to Entity.aliases if not already present

The net result: after Stage 3, some Requirements have identity IMPLEMENTS edges and
grounded=true. The remaining Requirements (grounded=false) will be handled by the Bridge.

Input: Entity and Function nodes in Neo4j, Requirement baseline embeddings
Output: merged Entity nodes, identity IMPLEMENTS edges, updated grounded flags

### stage4_enrich.py

Reads Entity and Chunk nodes from Neo4j. For each pair of entities that appear in the
same chunk or adjacent chunks, call vLLM to classify the relationship type: ENFORCES,
DEPENDS_ON, TRIGGERS, or NONE. Only create the edge if vLLM returns a non-NONE
relationship with confidence above SEMANTIC_THRESHOLD.

Creates ENFORCES, DEPENDS_ON, TRIGGERS edges between Entity nodes.

Input: Entity, Chunk, MENTIONS edges from Neo4j
Output: functional relation edges written to Neo4j

### stage5_gap_bridge.py

Reads all Entity pairs from Neo4j that have no direct relationship edge between them.
For each pair, compute embedding similarity. If similarity exceeds
EMBEDDING_SIMILARITY_THRESHOLD but no edge exists, create a SEMANTIC_INFERENCE edge
with method="embedding_inference".

This is Track 1's internal gap-bridging. It is NOT the Bridge stage. The Bridge stage
is a separate file that connects Track 1 and Track 2.

Input: Entity nodes from Neo4j
Output: SEMANTIC_INFERENCE edges written to Neo4j

---

## Track 2 — Code Pipeline

### stage_a_ast.py

Parses all Python source files in the target repository using tree-sitter. For each
file, extract:
- File-level metadata (path, last_modified, SHA-256 hash of content)
- All function definitions: name, signature, docstring, line_start, line_end, body text
- Class-level membership (which class each function belongs to, if any)

For each function, compute `lineage_id` as SHA-256 of the function body with all
comments stripped and all whitespace normalized. This hash is stable across renames.

Creates File nodes and Function nodes in Neo4j using upsert_node.
Creates DEFINED_IN edges (Function→File).

Rename detection: before upserting, check if a Function with the same lineage_id
already exists under a different name. If yes, update the existing node's name field,
add the old name to previous_names[], do NOT create a new node.

Input: path to the target repository (from config or command-line argument)
Output: File, Function nodes + DEFINED_IN edges written to Neo4j

### stage_b_callgraph.py

Reads all Function nodes from Neo4j. Builds a networkx DiGraph where nodes are function
IDs and edges represent calls. Call detection strategy:

For each function body (retrieved from the AST), scan for:
- Direct calls: `function_name(` patterns matched against known function names in the repo
- Attribute calls: `self.method_name(` and `object.method_name(` resolved where possible

Create CALLS edges in Neo4j for each detected call relationship. Set weight=1.0 for
direct calls.

Input: Function nodes from Neo4j
Output: CALLS edges written to Neo4j

### stage_c_summaries.py

Reads all Function nodes from Neo4j where llm_summary is empty or null. For each
function, send this exact prompt to vLLM:

```
System: You are a software architect. In exactly one sentence, describe what domain
concept or business requirement this function implements. Be specific to the domain,
not the implementation. Do not describe the code mechanics.

User: Function name: {name}
Signature: {signature}
Docstring: {docstring}
Body: {body}
```

Store the response string in Function.llm_summary. If the function has no docstring and
no body (e.g. abstract or stub), set llm_summary to the function name converted to a
human-readable phrase.

Input: Function nodes with empty llm_summary
Output: Function.llm_summary fields updated in Neo4j

### stage_d_incremental.py

This is the incremental update engine. It is called by the git pre-commit hook, not by
the main pipeline orchestrator.

Behavior:
1. Get the list of changed Python files from git: `git diff --name-only --cached`
2. For each changed file, compute SHA-256 of its current content
3. Compare against File.hash stored in Neo4j
4. If hash is different, re-run stage_a_ast and stage_b_callgraph on that file only
5. After re-running, count how many Function nodes in the changed file were added,
   removed, or modified (different lineage_id) as a fraction of total functions in
   the file
6. If that fraction exceeds CHANGE_SIGNIFICANCE_THRESHOLD, log a WARNING:
   "Significant code restructure detected in {file}. Recommend re-running Stage 3
   canonicalization to refresh code-vocab grounding."
7. For every function whose lineage_id changed (excluding renames already handled):
   - Check if it had an IMPLEMENTS edge
   - If yes, recompute embedding of its new llm_summary, compare against
     Requirement.baseline_embedding
   - If the new similarity has dropped more than 0.15 below the original similarity,
     add a property `drift_flagged: true` and `drift_delta: float` to that IMPLEMENTS
     edge
8. Re-run stage_c_summaries for all updated functions (those with changed lineage_id)

Input: git staging area, Neo4j state
Output: updated nodes/edges in Neo4j, drift flags on IMPLEMENTS edges, WARNING logs

---

## Bridge Stage

### bridge/stage_bridge.py

Runs after Track 1 Stage 5 and Track 2 Stage C are both complete.

Purpose: create similarity-tier IMPLEMENTS edges for all Requirements that are still
grounded=false (i.e., Stage 3 did not find an identity match for them).

Algorithm:
1. Pull all Requirement nodes where grounded=false
2. Pull all Function nodes where llm_summary is not empty
3. For each (Requirement, Function) pair not already connected by any IMPLEMENTS edge:
   a. Embed Requirement.description using nomic-embed-text
   b. Embed Function.llm_summary using nomic-embed-text
   c. Compute cosine similarity
   d. If similarity >= SIMILARITY_GROUNDING_THRESHOLD:
      - Create IMPLEMENTS edge with method="similarity", confidence=similarity
      - Do NOT set Requirement.grounded=true (similarity edges don't count as grounded)
4. Also attempt hybrid matching: for each ungrounded Requirement, check if any word
   in the Requirement.description (lowercased, stopwords removed) appears in the
   Function.name (snake_case split to words). If there is a token overlap AND the
   embedding similarity is above (SIMILARITY_GROUNDING_THRESHOLD - 0.1), create the
   edge anyway with an additional property `keyword_boosted: true`.

This is intentionally conservative. False positives in IMPLEMENTS edges produce noise
in impact reports and false negatives in ghost node detection. Prefer precision over
recall here.

Input: Requirement nodes (grounded=false), Function nodes (llm_summary populated)
Output: similarity-tier IMPLEMENTS edges written to Neo4j

---

## Output Modules

### outputs/ghost_node_report.py

The phantom requirement detector. This is a first-class pipeline output, not a debugging
utility.

Cypher query to execute:
```cypher
MATCH (r:Requirement)
WHERE NOT (:Function)-[:IMPLEMENTS]->(r)
RETURN r.req_id, r.description, r.priority, r.source
ORDER BY r.priority DESC, r.req_id ASC
```

Output format: a structured JSON report saved to `outputs/ghost_nodes_{timestamp}.json`
with the following shape:

```json
{
  "generated_at": "ISO timestamp",
  "total_requirements": int,
  "unimplemented_count": int,
  "unimplemented_fraction": float,
  "ghost_nodes": [
    {
      "req_id": "REQ-001",
      "description": "...",
      "priority": "High",
      "source": "extracted",
      "chunk_source": "Section title where this requirement was extracted from"
    }
  ]
}
```

Also print a human-readable summary to stdout.

### outputs/impact_report.py

Takes a changed function identifier (file::function_name) as input. Executes multi-hop
traversal:

```cypher
MATCH path = (fn:Function {id: $fn_id})-[:CALLS*0..{max_depth}]->(affected:Function)
RETURN affected, length(path) as hops
```

Then for each affected function:
```cypher
MATCH (fn:Function {id: $fn_id})-[impl:IMPLEMENTS]->(r:Requirement)-[:PART_OF|CONTAINS_CHUNK*]->(s:Section)
RETURN r, s, impl.confidence, impl.method
```

Apply confidence decay: final_confidence = impl.confidence * (HOP_DECAY_BASE ^ hops)
Filter out results below 0.3 confidence.

Output JSON report:
```json
{
  "changed_function": "file::name",
  "directly_affected_functions": [...],
  "transitively_affected_functions": [...],
  "affected_requirements": [
    {
      "req_id": "...",
      "description": "...",
      "section": "...",
      "confidence": float,
      "link_method": "identity" or "similarity",
      "tests_to_rerun": [...]
    }
  ]
}
```

### outputs/drift_report.py

Queries all IMPLEMENTS edges that have drift_flagged=true:

```cypher
MATCH (fn:Function)-[impl:IMPLEMENTS]->(r:Requirement)
WHERE impl.drift_flagged = true
RETURN fn.name, fn.file, r.req_id, r.description, impl.confidence,
       impl.drift_delta, r.baseline_embedding IS NOT NULL as has_baseline
ORDER BY impl.drift_delta ASC
```

Output is a JSON report saved to `outputs/drift_report_{timestamp}.json`.

### outputs/test_stub_generator.py

For each Requirement that has at least one identity IMPLEMENTS edge but no VERIFIED_BY
edge (implemented but untested):

```cypher
MATCH (fn:Function)-[impl:IMPLEMENTS {method: "identity"}]->(r:Requirement)
WHERE NOT (r)-[:VERIFIED_BY]->(:TestCase)
RETURN fn, r, impl
```

For each such (Function, Requirement) pair, call vLLM with this prompt:

```
System: You are a Senior QA Engineer. Generate a pytest test stub for the following.
Return ONLY a Python code block. No explanation, no markdown fences.

Requirement: {req_id} — {description}
Function under test: {signature}
Docstring: {docstring}
LLM summary: {llm_summary}

Generate a pytest function with:
- A descriptive test name
- A docstring explaining what is being tested
- Arrange/Act/Assert comments
- Parameterized inputs if applicable
- The assert statement must test the requirement, not just call the function
```

Save generated stubs to `outputs/test_stubs/test_{req_id}.py`. Create a
TestCase node for each generated stub with source="spec", status="NOT_RUN".
Create VERIFIED_BY edge from the Requirement to the TestCase.

### outputs/n8n_delivery.py

Sends the impact report JSON to the n8n webhook at N8N_WEBHOOK_URL via HTTP POST.
Includes a `Content-Type: application/json` header. If the webhook returns a non-200
status, log the error and continue (do not crash the pipeline).

---

## Git Hook

### hooks/pre-commit

A bash script that the developer installs by copying or symlinking to `.git/hooks/pre-commit`.

The hook must:
1. Detect if any `.py` files are staged
2. If yes, run `python unified_kg/track2/stage_d_incremental.py` from the repo root
3. If stage_d_incremental exits with code 1 (hard error), abort the commit with an
   explanatory message
4. If stage_d_incremental exits with code 2 (significant change warning), print the
   warning but allow the commit to proceed
5. If no Python files are staged, exit 0 immediately

The hook file must have execute permission (chmod +x).

Include a `hooks/install_hook.sh` script that copies the pre-commit hook to
`.git/hooks/pre-commit` with the correct permissions.

---

## app_pipeline.py — Streamlit Orchestrator

The main entry point. Extends Project B's existing app_pipeline.py pattern.

The UI must have:

**Sidebar controls:**
- Input: PDF file uploader for Track 1
- Input: Repository path text input for Track 2
- Checkbox: "Run Track 1 (Document)" defaulting to True
- Checkbox: "Run Track 2 (Code)" defaulting to True
- Checkbox: "Run Bridge" defaulting to True
- Button: "Run pipeline"
- Button: "Generate reports"

**Main area:**
- Progress bar and stage-by-stage status updates as the pipeline runs
- On completion: display summary metrics fetched from Neo4j:
  - Total Requirements extracted
  - Requirements with identity IMPLEMENTS edges (grounded)
  - Requirements with no IMPLEMENTS edge at all (ghost nodes) shown in red
  - Total Functions parsed
  - Total CALLS edges
  - Total IMPLEMENTS edges (split by method: identity vs similarity)
- A text input: "Analyze impact of change to function:" with a Run button that calls
  impact_report.py and displays the result inline
- A "Download ghost node report" button
- A "Download drift report" button

**Stage execution order (enforced by the orchestrator):**

If both tracks are enabled:
1. stage_a_ast (Track 2)
2. stage_b_callgraph (Track 2)
3. stage_c_summaries (Track 2)
4. stage0_ingest (Track 1) — runs after Track 2 so Stage 3 can receive function vocab
5. stage0b_merge (Track 1)
6. stage1_structural (Track 1)
7. stage2_extract (Track 1) — runs independently, no code vocab input
8. stage3_canonicalize (Track 1) — runs with Function nodes available in Neo4j
9. stage4_enrich (Track 1)
10. stage5_gap_bridge (Track 1)
11. stage_bridge (Bridge)
12. ghost_node_report (auto-run after bridge)
13. drift_report (auto-run after bridge)

If only Track 1 is enabled: stages 4–12 in order (Stage 3 Part 2 is skipped automatically).
If only Track 2 is enabled: stages 1–3 only.

---

## requirements.txt

Include all packages needed. Do not pin to versions unless a specific version is required
for a known compatibility reason. Use the following packages (add any others that the
implementation requires):

```
streamlit
neo4j
networkx
numpy
scikit-learn
tree-sitter
tree-sitter-python
requests
python-dotenv
pytest
```

---

## Self-Review Checklist (Mandatory After Implementation)

After writing all code, you must perform a complete self-review. Go through every file
and verify each of the following. Fix every issue you find without being asked.

**Schema consistency:**
- [ ] Every node written to Neo4j has exactly the properties defined in the schema section.
      No extra properties, no missing required properties.
- [ ] Every edge written to Neo4j has exactly the edge type and properties defined in
      the edge schema section.
- [ ] IMPLEMENTS edges all have a `method` property that is exactly "identity" or "similarity".
      No IMPLEMENTS edges are created without this property.
- [ ] Requirement.grounded is set to true when and only when an identity IMPLEMENTS edge
      is created. Similarity IMPLEMENTS edges must NOT set grounded=true.
- [ ] Function.baseline_embedding is stored when the first IMPLEMENTS edge is created for
      that function (needed for future drift detection).

**Service connection hygiene:**
- [ ] Every file that calls an external service (Ollama, vLLM, NIM, Neo4j, n8n) has a
      try/except around the connection, prints a clear error, and either exits cleanly or
      returns a graceful fallback.
- [ ] No file has a hardcoded URL, port, model name, or threshold. Everything comes from
      config.py.

**Stage independence (critical):**
- [ ] stage2_extract.py does NOT import from track2/ or read Function nodes from Neo4j.
      It must be impossible for Stage 2 to be influenced by code vocabulary.
- [ ] stage3_canonicalize.py reads Function nodes from Neo4j only in Part 2 (grounded
      canonicalization), and Part 2 is wrapped in a guard: if no Function nodes exist,
      skip Part 2 and log a warning.

**Incremental update correctness:**
- [ ] stage_d_incremental.py reads only staged files from git, not all changed files.
- [ ] Rename detection in stage_a_ast.py matches by lineage_id (content hash), not by
      name. A rename must update the existing node's name, not delete and recreate.
- [ ] Drift detection in stage_d_incremental.py only flags edges where the similarity
      drop is > 0.15, not where it is simply below threshold.

**Ghost node detector:**
- [ ] The Cypher query in ghost_node_report.py exactly matches what is specified in this
      document. Test it manually against a Neo4j instance with known data.
- [ ] The output JSON has all required fields including chunk_source (the section title
      the requirement was extracted from). This requires a JOIN against EXTRACTED_FROM
      and CONTAINS_CHUNK edges.

**Two-tier IMPLEMENTS edges:**
- [ ] identity edges are created only in stage3_canonicalize.py Part 2.
- [ ] similarity edges are created only in bridge/stage_bridge.py.
- [ ] No other file creates IMPLEMENTS edges.

**Output files:**
- [ ] All report files are written to `outputs/` with timestamps in the filename so that
      multiple runs do not overwrite each other.
- [ ] test_stub_generator.py saves stubs to `outputs/test_stubs/` and that directory is
      created if it does not exist.

**Orchestrator:**
- [ ] app_pipeline.py runs stages in exactly the order specified in this document.
- [ ] If Track 2 is not selected, Stage 3 Part 2 is silently skipped (not errored).
- [ ] If Track 1 is not selected, the bridge stage is not run.
- [ ] Every stage updates the Streamlit progress bar before and after execution.

**Git hook:**
- [ ] hooks/pre-commit is a valid bash script with `#!/bin/bash` as the first line.
- [ ] hooks/install_hook.sh correctly copies the hook and sets execute permissions.
- [ ] The hook only runs stage_d_incremental when `.py` files are actually staged.

**Import and path hygiene:**
- [ ] No file uses sys.path manipulation or relative imports that would break when run
      from a different working directory.
- [ ] All file path construction uses pathlib.Path, not string concatenation.
- [ ] The `unified_kg/` directory contains an `__init__.py` so it is a proper package.
      Each subdirectory (track1, track2, bridge, outputs) also has `__init__.py`.

**Tests:**
- [ ] tests/test_track2.py contains at minimum:
      - A test that stage_a_ast correctly computes lineage_id for a synthetic function body
      - A test that rename detection works: same lineage_id, different name → existing node updated
      - A test that CHANGE_SIGNIFICANCE_THRESHOLD logic fires at the correct fraction
- [ ] tests/test_bridge.py contains at minimum:
      - A test that similarity-tier edges are NOT created for pairs below threshold
      - A test that identity edges (created by Stage 3) are not duplicated by the Bridge
- [ ] tests/test_outputs.py contains at minimum:
      - A test that ghost_node_report correctly identifies a Requirement with no IMPLEMENTS edge
      - A test that impact_report applies confidence decay correctly (hop 2 = HOP_DECAY_BASE^2)

**Final sanity check:**
- [ ] `python -m pytest unified_kg/tests/ -v` runs without import errors (even if some
      tests fail due to no running Neo4j — import errors are not acceptable).
- [ ] `python unified_kg/app_pipeline.py --help` or Streamlit startup does not crash on
      import.
- [ ] Every Python file passes `python -m py_compile <file>` with no syntax errors.

---

## What Not to Build

Do not build any of the following. They are explicitly out of scope.

- A REST API or Flask service (the existing ast_service.py pattern is discarded)
- Any frontend other than the Streamlit app
- Authentication or multi-user support
- Docker or containerization
- Any CI/CD pipeline configuration
- Database migration tooling
- Anything that modifies the original project_A or project_B directories

---

## Sequence Summary

```
Step 1:  Create unified_kg/ directory structure with all __init__.py files
Step 2:  Write config.py
Step 3:  Write neo4j_driver.py and schema_init.cypher
Step 4:  Write requirements.txt
Step 5:  Write all Track 2 stages (stage_a_ast, stage_b_callgraph, stage_c_summaries,
         stage_d_incremental) — these have no dependencies on Track 1
Step 6:  Write all Track 1 stages in order (stage0 through stage5) — stage3 depends on
         Track 2 being runnable
Step 7:  Write bridge/stage_bridge.py
Step 8:  Write all output modules (ghost_node_report, impact_report, drift_report,
         test_stub_generator, n8n_delivery)
Step 9:  Write app_pipeline.py orchestrator
Step 10: Write hooks/pre-commit and hooks/install_hook.sh
Step 11: Write tests/
Step 12: Perform complete self-review against every item in the self-review checklist
Step 13: Fix all issues found in self-review
Step 14: Run `python -m py_compile` on every .py file and fix any syntax errors
Step 15: Run `python -m pytest unified_kg/tests/ -v` and fix any import errors
```

Do not skip any step. Do not proceed to a later step while a known issue in an earlier
step is unresolved.