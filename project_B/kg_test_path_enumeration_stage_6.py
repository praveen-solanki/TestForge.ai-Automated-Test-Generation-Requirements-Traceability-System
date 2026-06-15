import json
import os
import hashlib

# Import centralized configuration
try:
    from config import SEMANTIC_EDGES, STRUCTURAL_EDGES, STRUCTURAL_LABELS, STAGE_4_ENRICHED, STAGE_6_PATHS, STAGE_6_REPORT
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import SEMANTIC_EDGES, STRUCTURAL_EDGES, STRUCTURAL_LABELS, STAGE_4_ENRICHED, STAGE_6_PATHS, STAGE_6_REPORT

TRAVERSABLE_EDGES = SEMANTIC_EDGES.union(STRUCTURAL_EDGES)

# These will be overridden by the pipeline or set via environment/args if run standalone
INPUT_GRAPH = os.path.join(os.getcwd(), STAGE_4_ENRICHED)
OUTPUT_PATHS = os.path.join(os.getcwd(), STAGE_6_PATHS)
OUTPUT_REPORT = os.path.join(os.getcwd(), STAGE_6_REPORT)

def get_path_signature(nodes, edges):
    edge_types = "-".join([e["type"] for e in edges])
    return f"{nodes[0]['id']}_{nodes[-1]['id']}_{edge_types}"

def score_path(nodes, edges):
    depth = len(edges)
    min_conf = min([e.get("properties", {}).get("confidence", 1.0) for e in edges]) if edges else 1.0
    coverage = len({n["properties"].get("title", "") for n in nodes if n["label"] in ["Section", "Subsection"]})
    return round((depth * 0.3) + (min_conf * 0.5) + (coverage * 0.2), 2), min_conf

def get_human_readable(nodes, edges):
    narrative = []
    for i in range(len(edges)):
        n_curr, n_next = nodes[i], nodes[i+1]
        name_curr = n_curr["properties"].get("name") or n_curr["properties"].get("title") or n_curr["label"]
        name_next = n_next["properties"].get("name") or n_next["properties"].get("title") or n_next["label"]
        if i == 0: narrative.append(f"Chunk (pg {n_curr['properties'].get('page')})" if n_curr["label"] == "Chunk" else f"{n_curr['label']} '{name_curr}'")
        narrative.append(f"{edges[i]['type']} {n_next['label']} '{name_next}'")
    return " ".join(narrative)

def main():
    if not os.path.exists(INPUT_GRAPH): return
    with open(INPUT_GRAPH, 'r') as f: graph = json.load(f)
    nodes_map = {n["id"]: n for n in graph["nodes"]}
    adj = {nid: [] for nid in nodes_map}
    for edge in graph["edges"]:
        if edge["type"] in TRAVERSABLE_EDGES:
            adj[edge["from"]].append(edge)

    mentions = {e["from"] for e in graph["edges"] if e["type"] == "MENTIONS"}
    anchors = [nid for nid in nodes_map if nodes_map[nid]["label"] == "Chunk" and nid in mentions]
    
    all_paths = []
    def find_paths(u_id, current_nodes, current_edges, depth):
        if depth >= 3: 
            return
            
        for edge in adj[u_id]:
            v_id = edge["to"]
            if any(n["id"] == v_id for n in current_nodes): continue
            
            new_nodes = current_nodes + [nodes_map[v_id]]
            new_edges = current_edges + [edge]
            
            if nodes_map[v_id]["label"] not in STRUCTURAL_LABELS:
                all_paths.append((new_nodes, new_edges))
            
            find_paths(v_id, new_nodes, new_edges, depth + 1)

    for anchor_id in anchors: 
        find_paths(anchor_id, [nodes_map[anchor_id]], [], 0)

    best_paths = {}
    for nodes, edges in all_paths:
        score, min_conf = score_path(nodes, edges)
        if score < 0.4: continue 
        
        sig = "-".join([n["id"] for n in nodes])
        
        if sig not in best_paths:
            source_section, source_subsection = "Document Preamble", "General"
            start_node = nodes[0]
            for edge in graph["edges"]:
                if edge["to"] == start_node["id"]:
                    parent = nodes_map.get(edge["from"])
                    if parent and parent["label"] == "Subsection":
                        source_subsection = parent["properties"].get("title", source_subsection)
                        for edge2 in graph["edges"]:
                            if edge2["to"] == parent["id"]:
                                grandparent = nodes_map.get(edge2["from"])
                                if grandparent and grandparent["label"] == "Section":
                                    source_section = grandparent["properties"].get("title", source_section)
            
            best_paths[sig] = {
                "path_id": f"path_{hashlib.md5(sig.encode()).hexdigest()[:8]}",
                "path_type": "relationship",
                "score": score, 
                "nodes": nodes, 
                "edges": edges,
                "human_readable": get_human_readable(nodes, edges),
                "source_section": source_section, 
                "source_subsection": source_subsection, 
                "confidence": min_conf
            }

    sorted_paths = sorted(best_paths.values(), key=lambda x: x["score"], reverse=True)[:300]

    with open(OUTPUT_PATHS, 'w') as f: json.dump(sorted_paths, f, indent=2)
    with open(OUTPUT_REPORT, 'w') as f: json.dump({"total_paths": len(sorted_paths)}, f, indent=2)

if __name__ == "__main__": main()
