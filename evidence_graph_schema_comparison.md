# Graph Schema Comparison

## Field-Level Comparison

| Component | Project A (Impact Graph) | Project B (Knowledge Graph) | Similar? |
|-----------|--------------------------|-----------------------------|----------|
| **Root Keys** | `impact`, `graph`, `functions` | `metadata`, `nodes`, `edges` | **Partial** |
| **Node Structure** | Flat list of strings (in `graph.nodes`) | List of Objects: `{id, label, properties}` | **NO** |
| **Edge Structure** | `{"from", "to", "type"}` | `{"from", "to", "type"}` | **YES** |
| **Node Identity** | Function name (string) | Hash-based ID (e.g., `chunk_...`, `Entity_...`) | **NO** |
| **Edge Types** | Hardcoded `CALLS` | `CONTAINS_SECTION`, `MENTIONS`, `SEMANTIC_RELATION` | **NO** |

## Schema Details

### Project A (Simplified Schema)
- **Nodes**: Function identifiers (strings).
- **Edges**: Directed relationships representing code execution flow.
- **Nesting**: The `impact` key contains a secondary mapping of reachability paths, which is not present in the graph structure itself.

### Project B (Enriched Schema)
- **Nodes**: Complex objects with distinct labels (`Document`, `Section`, `Chunk`, `Entity`).
- **Properties**: Each node type has a specific property schema (e.g., `Chunk` has `page`, `body`, `ymin`; `Section` has `order`).
- **Nesting**: All data is strictly contained within `nodes` and `edges` arrays.
