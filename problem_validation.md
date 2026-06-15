# Problem Validation Report: Unified Code-KG Project

This report evaluates the validity, value, and feasibility of merging **Project A** (Static Code Analysis) and **Project B** (Knowledge Graph Pipeline) into a unified traceability system.

---

## PROBLEM 1 — Spec-Code-Test Drift

### Does this problem actually exist?
**Yes.** Based on the analysis of `project_A/rtm_generator.py` and `project_B/app_pipeline.py`:
- **Project A** maps requirements to test IDs using embeddings, but it treats the "test" as a text block. It has no link to the actual implementation functions.
- **Project B** maps document chunks to synthesized test cases, but it stops at the "documentation" boundary. It has no knowledge of whether those test cases exist in code or if the code implements the requirements.
- Currently, there is a "missing link" between **Source Code (A)** and **Requirements (B)**.

### Is it worth solving?
**High Value.** In complex systems, "phantom requirements" (documented but not implemented) and "rogue code" (implemented but not documented) are primary sources of technical debt. Automated detection of these gaps would significantly reduce manual audit overhead.

### Is the graph-based approach the best way?
**Yes.** A unified graph allows for N-way traceability. By adding an `IMPLEMENTS` edge between a Code Node (Project A) and a Requirement Node (Project B), you can perform bi-directional reachability queries. 
- **Alternative**: A simple relational database (SQL) could track these links, but the **drift detection** part (semantic comparison) benefits from the graph's ability to aggregate context (e.g., comparing a Requirement against a Function *and its callers*).

### Risks & Blind Spots
- **Semantic Gap**: Code and requirements are written in different "languages." A requirement says "The system must authenticate users," but the code says `def check_token(t: str)`. Embedding similarity between these two strings is often low. You will likely need an intermediate "Code Summary" step (using an LLM) before comparing to requirements.

---

## PROBLEM 2 — Spec-Aware Impact Analysis

### Does this problem actually exist?
**Yes.** 
- **Project A** provides `analyze_impact` in `impact_analysis_when_changes.py`, which is purely functional (Func A -> Func B).
- Because Project A has no concept of requirements, it cannot tell a developer: *"Changing this utility function breaks the 'Data Encryption' requirement in Section 4.2."*
- This creates a cognitive load where the developer must guess the business impact of a low-level change.

### Is it worth solving?
**Extremely Valuable.** This is the "Holy Grail" of change management. It transforms a technical report (a list of 50 affected functions) into a business report (affected features and compliance sections). This is especially critical for PR reviews.

### Is the graph-based approach the best way?
**Yes.** This is a classic graph traversal problem.
- **Logic**: `Function (Changed) -> [CALLS] -> Function (Impacted) -> [IMPLEMENTS] -> Requirement -> [PART_OF] -> HLD Section`.
- A graph naturally handles the transitive nature of this impact.

### Risks & Blind Spots
- **Noise/Impact Explosion**: If a widely used utility function (e.g., `logger` or `db_connector`) changes, a graph traversal will mark *every* requirement as affected. You need a way to filter or weigh edges (e.g., "Confidence" or "Impact Severity") to keep the results actionable.

---

## PROBLEM 3 — Daily Usability / Incremental Updates

### Does this problem actually exist?
**Yes, critically.**
- **Project B** is a heavy 8-stage pipeline. `nemotron_..._stage_0.py` and `kg_llm_extraction_stage_2.py` are computationally expensive and slow (relying on multiple LLM calls). 
- **Project A** is fast (static analysis) but currently fragile due to hardcoded paths.
- Running Project B's full pipeline on every `git commit` is impossible in its current form.

### Is it worth solving?
**Mandatory.** If the tool isn't fast enough for daily use, it will only be run for "quarterly audits," at which point the drift (Problem 1) will already be too large to fix easily.

### Is the graph-based approach the best way?
**Yes, with caveats.** Graphs allow for **partial updates**. You can re-scan a single changed file, update its AST nodes, and only re-calculate the specific edges connected to those nodes.
- **Simpler way?**: For the *code* side, yes—simple incremental indexing. But for the *linkage* to requirements, you still need to determine if the change affected the *semantic* relationship to the HLD, which is the harder part.

### Risks & Blind Spots
- **Entity Resolution Consistency**: If you update only one part of the graph, you risk "orphaning" entities. If `Function_A` was renamed to `Function_B`, the graph needs to know this is a rename, not a deletion and a new addition, otherwise the `IMPLEMENTS` links from the HLD will be lost.
- **The "Document Side" Bottleneck**: While code changes daily, the HLD changes less frequently. The real challenge is making the **code-side** update fast enough to bridge to a **static document-side** graph.
