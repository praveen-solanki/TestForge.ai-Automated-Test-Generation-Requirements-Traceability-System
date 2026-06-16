# Drift Detection Analysis & Incremental Updater Design

## 1. Existing Drift Detection Logic in the Codebase
There is currently a drift detection mechanism implemented in the codebase, primarily residing in `unified_kg/track2/stage_d_incremental.py` and `unified_kg/outputs/drift_report.py`. 

- **"drift"**:
  - `unified_kg/track2/stage_d_incremental.py`: Contains a section `# Drift detection`. It checks if a function's `lineage_id` has changed. If so, it computes a new similarity score. If `(old_sim - new_sim) > 0.15`, it executes a Cypher query setting `r.drift_flagged = true` and `r.drift_delta = $delta` on the `IMPLEMENTS` edge.
  - `unified_kg/outputs/drift_report.py`: Queries Neo4j for `MATCH (fn:Function)-[impl:IMPLEMENTS]->(r:Requirement) WHERE impl.drift_flagged = true RETURN ... impl.drift_delta as drift_delta...` to generate a report.
- **"baseline"**:
  - `unified_kg/track1/stage3_canonicalize.py`: Sets `"baseline_embedding": f_emb` on `Function` nodes and checks `req.get('baseline_embedding')`. 
  - `unified_kg/bridge/stage_bridge.py`: Uses `req_emb = req.get('baseline_embedding')` to fetch the stored requirement embedding for similarity checks.
- **"delta"**:
  - `unified_kg/track2/stage_d_incremental.py`: Calculates `delta = old_sim - new_sim` and stores it as the `drift_delta` property on the `IMPLEMENTS` edge.
- **"threshold"**:
  - Defined in `unified_kg/config.py` (e.g., `SEMANTIC_THRESHOLD`, `CHANGE_SIGNIFICANCE_THRESHOLD`).
  - Used in `stage_d_incremental.py` to check for structural significance (`if (changed_count / len(old_lineage)) > config.CHANGE_SIGNIFICANCE_THRESHOLD:`).

## 2. Properties Stored on `IMPLEMENTS` Edges in Stage 10
When Stage 10 (`unified_kg/bridge/stage_bridge.py`) creates an `IMPLEMENTS` edge between a Function and a Requirement, it stores the following properties:
- `similarity` (float): The cosine similarity between the requirement's baseline embedding and the function's summary embedding.
- `method` (string): Set to `"similarity"`.
- `confidence` (float): Identical to the `similarity` score (unless artificially maxed out by keyword boosting).
- `created_at` (string): ISO format timestamp (`datetime.datetime.now().isoformat()`).
- `keyword_boosted` (boolean): Optional; only written if the function name shares tokens with the requirement description and similarity is boosted.

*(Note: `unified_kg/track1/stage3_canonicalize.py` also creates `IMPLEMENTS` edges with method `"identity"`, storing `similarity`, `method`, `confidence`, and `created_at`)*.

## 3. Persistent Storage of Embeddings
Yes, embeddings are persistently stored in the **Neo4j database as node properties**. They are not stored in flat files on disk.
- **Node Type:** `Requirement`
  - **Exact Property:** `baseline_embedding` (array of floats, set during extraction).
- **Node Type:** `Function`
  - **Exact Property:** `baseline_embedding` (array of floats, set during Stage 3 identity grounding, representing the embedding of the function's LLM summary).

## 4. Current Function Change Comparison Flow
When a function changes (as detected in `stage_d_incremental.py`):
1. It extracts the new AST and `lineage_id`.
2. It detects a change if `fid in old_lineage and old_lineage[fid] != fn_data['lineage_id']`.
3. It does **NOT** compare the new function's embedding against the old embedding.
4. Instead, it re-runs the expensive 72B vLLM model to get a new summary: `new_summary = stage_c_summaries.get_llm_summary(fn_data)`.
5. It then makes two HTTP calls to Ollama to embed the `new_summary` AND the raw text of `req['description']` to compute `new_sim`.
6. Finally, it compares the similarity scores: `old_sim = impl['similarity']`. If `old_sim - new_sim > 0.15`, it flags the edge as drifted.

## 5. Properties of the `Function` Node in Neo4j
Based on the code, a `Function` node currently stores:
- `id` (string): e.g., `fn:path::name`
- `name` (string)
- `signature` (string)
- `docstring` (string)
- `lineage_id` (string): SHA-256 hash of the normalized body
- `file` (string): Relative file path
- `line_start` (integer)
- `line_end` (integer)
- `body` (string): Raw source code of the function
- `previous_names` (array of strings): Added during Stage A if the function was renamed.
- `llm_summary` (string): Added during Stage C.
- `baseline_embedding` (array of floats): Added during Stage 3 (only for identity-grounded functions).

---

## 6. Proposed Lightweight Incremental Updater Design

To solve the "Daily Usability" problem and keep execution under 10 seconds, we must **never run Stage C (vLLM)** during a pre-commit hook.

### Minimum Additional Data Required
To avoid calling the 72B LLM model, we must shift from "Summary-to-Requirement" comparison to "Code-to-Code" comparison. 
- **Required Property:** We must store a new property called `baseline_code_embedding` on the `Function` node during the full pipeline run. This embedding is generated from the cheap Ollama model using the raw `body` (or `docstring` + `signature`) of the function.

### The Exact "Drift" Comparison
- **What is compared:** The embedding of the *new, modified raw function code* against the *stored `baseline_code_embedding`* of the function. 
- **Similarity Metric:** Cosine Similarity using the local Ollama embedding model (`nomic-embed-text`), which takes < 50ms per function.
- **Threshold:** A strict similarity drop threshold (e.g., `< 0.85`). If the code's structural/semantic embedding deviates too far from its original baseline, we assume it no longer fulfills the originally mapped requirement.

### Trigger Conditions
- **When to check:** The pre-commit hook should trigger `incremental_check.py` on every commit involving `.py` files.
- **When to execute drift math:** Inside the script, the drift math is ONLY executed if:
  1. The AST parser determines the function's `lineage_id` has changed (meaning the logic changed, not just whitespace/comments).
  2. The function **already has** an established `IMPLEMENTS` edge to a `Requirement`. (If there is no `IMPLEMENTS` edge, there is no business logic to drift away from, so we skip it).