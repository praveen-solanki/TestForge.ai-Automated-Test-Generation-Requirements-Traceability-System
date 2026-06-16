# Incremental Knowledge Graph Updater - Design Document

## 1. Analysis of Current System

### 1.1 Expensive vs. Cheap Stages
| Stage | Tech | Cost | Status for Incremental |
| :--- | :--- | :--- | :--- |
| **Stage 0, 1, 2, 3 (Spec)** | vLLM / PDF | **High** (Minutes) | **SKIP** (Only run on PDF change) |
| **Stage A (AST)** | Tree-Sitter | **Low** (Milliseconds) | **RUN** (Only for changed files) |
| **Stage B (Callgraph)** | Regex / Neo4j | **Low** (Seconds) | **RUN** (Only for affected functions) |
| **Stage C (Summaries)** | vLLM (72B) | **High** (30s / fn) | **CONDITIONAL** (Only if logic changed) |
| **Stage 10 (Bridge)** | Ollama / Sim | **Moderate** | **RUN** (Incremental check for changed fns) |

### 1.2 Impact of a Single File Change
*   **Nodes Updated:** `File` (hash/mtime), `Function` (body/signature/lineage_id).
*   **Edges Recalculated:**
    *   `DEFINED_IN`: Simple upsert.
    *   `CALLS`: Functions in the changed file must have their outbound calls re-scanned.
    *   `IMPLEMENTS`: If the `lineage_id` (logic hash) changed, the semantic link to requirements must be re-validated.

### 1.3 Change Detection Status
*   **Existing Hashing:** `stage_a_ast.py` currently calculates `file_hash` (SHA-256 of full file) and `lineage_id` (SHA-256 of normalized function body).
*   **Rename Detection:** Stage A already has logic to detect renames by matching `lineage_id` within the same file.

### 1.4 Lineage ID Details
*   **Property Name:** `lineage_id`
*   **Created By:** `unified_kg/track2/stage_a_ast.py`
*   **Logic:** `hashlib.sha256(normalized_code).hexdigest()`. Normalization strips comments and whitespace.

---

## 2. Proposed Design: `incremental_check.py`

### 2.1 Trigger & Scope
*   **Execution:** Triggered via `.git/hooks/pre-commit` or manual `python incremental_check.py`.
*   **Scope:** Only processes `.py` files returned by `git diff --cached --name-only`.

### 2.2 Functional Flow (The "10-Second" Loop)
1.  **Change Discovery (1s):** Run `git diff` to get a list of staged Python files.
2.  **Fast AST Update (2s):**
    *   For each changed file, run `extract_ast(file_path)`.
    *   Update Neo4j nodes.
    *   Identify which functions have a *new* `lineage_id` (meaning actual logic changed, not just comments).
3.  **Local Bridge Re-verification (3s):**
    *   For functions with changed `lineage_id`, re-calculate embeddings via Ollama (Nomic-Embed is sub-second for single strings).
    *   Query Neo4j for all `Requirement` nodes.
    *   Perform cosine similarity check locally (Python) and upsert `IMPLEMENTS` edges for that specific function.
4.  **Impact & Risk Audit (2s):**
    *   Query Neo4j: `MATCH (fn:Function)-[:IMPLEMENTS]->(req:Requirement)` where `fn` is in the changed set.
    *   Check `req.priority`.
    *   Check for missing `VERIFIED_BY` edges to `TestCase` nodes.

### 2.3 Terminal Report Format
```text
UKG Incremental Check: 3 files changed.
--------------------------------------------------
[MODIFIED] main.py :: parse_pipeline
  -> Impacts: REQ-426 (DAG Validation) [High Priority]
  -> Risk: NO TEST COVERAGE FOUND for this requirement.

[MODIFIED] auth.py :: validate_token
  -> Impacts: REQ-174 (JWT Auth) [Critical Priority]
  -> Status: Verified by test_REQ-174.py

[!] COMMIT BLOCKED: Critical requirement REQ-426 is impacted without test verification.
```

### 2.4 Pre-Commit Integration
*   The script will `sys.exit(1)` if a "High" or "Critical" requirement is touched without an existing `VERIFIED_BY` relationship in the graph.
*   It provides a `--force` flag to bypass if the developer is aware.

---

## 3. Why this solves the "Daily Usability" Problem
*   **No vLLM (72B) Calls:** By using `lineage_id` to detect changes and `Ollama` for fast embedding re-calculation, we skip the 30-second-per-function LLM summaries.
*   **Incremental Graph Updates:** We don't rebuild the whole 67,000-edge bridge; we only update the ~400 edges for the specific functions being committed.
*   **Instant Feedback:** The developer gets a "business logic" warning before the code even leaves their machine.
