# Unified Code-KG Graph Schema

This schema unifies the **Static Analysis** of Project A with the **Knowledge Graph** of Project B. It is designed to support multi-hop impact analysis, semantic drift detection, and incremental updates.

---

## 1. Node Definitions

| Node Label | Source | Properties | Description |
|:---|:---|:---|:---|
| **`Document`** | Proj B | `name`, `version`, `hash` | The root HLD or Req specification. |
| **`Section`** | Proj B | `title`, `order`, `level` | Hierarchy within the document. |
| **`Chunk`** | Proj B | `body`, `page`, `vlm_summary` | Atomic text block from the PDF/Spec. |
| **`Requirement`**| Mixed | `req_id`, `description`, `priority` | Logical requirement (extracted or inferred). |
| **`File`** | Proj A | `path`, `commit_sha`, `last_modified` | The physical source code file. |
| **`Function`** | Proj A | `name`, `signature`, `docstring`, `lineage_id` | A tree-sitter extracted function. |
| **`Entity`** | Proj B | `name`, `aliases`, `category` | Domain concepts (e.g., "OAuth", "Azure"). |
| **`TestCase`** | Mixed | `test_id`, `source` (`code` \| `spec`), `status` | Manual code tests or LLM-synthesized cases. |

### The `lineage_id` & `rename_lineage`
To support **Problem 3 (Incremental Updates)**:
- Every code node has a `lineage_id` (a content-stable hash of its logic/body, ignoring comments).
- Nodes also track `previous_names: []` to maintain traceability when a developer renames `process_user` to `handle_user_login`.

---

## 2. Edge Definitions (The Unified Mesh)

| Edge Type | From | To | Property | Description |
|:---|:---|:---|:---|:---|
| **`PART_OF`** | `Section` | `Document` | | Document hierarchy. |
| **`MENTIONS`** | `Chunk` | `Entity` | `confidence` | LLM-detected concept in text. |
| **`CALLS`** | `Function` | `Function` | **`weight`** | Code-level dependency (Static Analysis). |
| **`IMPLEMENTS`**| `Function` | `Requirement`| `similarity` | The link between code and spec. |
| **`VERIFIED_BY`**| `Requirement`| `TestCase` | `coverage` | Maps specs to their verification logic. |
| **`DEFINED_IN`** | `Function` | `File` | | Links code symbols to their location. |

### The `confidence_decay` for Impact Traversal
To support **Problem 2 (Spec-Aware Impact)**:
- Impact analysis uses a **Multiplicative Decay Model**.
- If `Function A` changes:
  - `CALLS` edge has a default `weight: 1.0` (direct impact).
  - Traversal depth $d$ reduces impact: $Impact = Weight^d$.
  - When the traversal hits a `Requirement` node via an `IMPLEMENTS` edge, the final score represents the "Likelihood of Req Violation."

---

## 3. Grounded JSON Sample (Unified)

Based on `evidence_project_A_graph_sample.json` and `evidence_project_B_graph_sample.json`.

```json
{
  "nodes": [
    {
      "id": "code:app.py::process_data",
      "label": "Function",
      "properties": {
        "name": "process_data",
        "lineage_id": "hash_v1_abc",
        "docstring": "Processes raw input from n8n webhook.",
        "file": "project_A/test.txt"
      }
    },
    {
      "id": "req:REQ-001",
      "label": "Requirement",
      "properties": {
        "req_id": "REQ-001",
        "description": "System must handle BMP to PNG conversion.",
        "priority": "High"
      }
    },
    {
      "id": "test:generated:test_generated.py::test_bmp_conversion",
      "label": "TestCase",
      "properties": {
        "source": "spec",
        "status": "NOT_RUN"
      }
    }
  ],
  "edges": [
    {
      "from": "code:app.py::process_data",
      "to": "req:REQ-001",
      "type": "IMPLEMENTS",
      "properties": {
        "similarity": 0.89,
        "method": "embedding_comparison"
      }
    },
    {
      "from": "req:REQ-001",
      "to": "test:generated:test_generated.py::test_bmp_conversion",
      "type": "VERIFIED_BY",
      "properties": {
        "coverage": 1.0
      }
    },
    {
      "from": "code:main.py::controller",
      "to": "code:app.py::process_data",
      "type": "CALLS",
      "properties": {
        "weight": 1.0,
        "static_analysis": "direct_call"
      }
    }
  ]
}
```

---

## 4. Query Scenario: Impact Analysis
**Input**: Change in `app.py::process_data`
1. **Step 1 (Code Impact)**: Find all nodes that `CALL` this function transitively.
2. **Step 2 (Trace to Spec)**: Follow `IMPLEMENTS` edges from all affected functions.
3. **Step 3 (Trace to Validation)**: Follow `VERIFIED_BY` edges from those Requirements to find which Tests must be re-run.
4. **Result**: "Changing `process_data` impacts **REQ-001** (89% confidence) and requires running **test_bmp_conversion**."
