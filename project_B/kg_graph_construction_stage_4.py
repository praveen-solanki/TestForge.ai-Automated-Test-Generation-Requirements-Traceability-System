import json
import os
import hashlib

# Import centralized configuration
try:
    from config import STAGE_1_GRAPH, STAGE_3_CANONICAL, STAGE_3_RESOLVED, STAGE_4_ENRICHED, STAGE_4_REPORT
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import STAGE_1_GRAPH, STAGE_3_CANONICAL, STAGE_3_RESOLVED, STAGE_4_ENRICHED, STAGE_4_REPORT

# These will be overridden by the pipeline or set via environment/args if run standalone
INPUT_GRAPH = os.path.join(os.getcwd(), STAGE_1_GRAPH)
INPUT_CANONICAL = os.path.join(os.getcwd(), STAGE_3_CANONICAL)
INPUT_RESOLVED = os.path.join(os.getcwd(), STAGE_3_RESOLVED)
OUTPUT_ENRICHED = os.path.join(os.getcwd(), STAGE_4_ENRICHED)
OUTPUT_REPORT = os.path.join(os.getcwd(), STAGE_4_REPORT)

def generate_id(name, label):
    h = hashlib.md5(name.lower().encode()).hexdigest()[:8]
    return f"{label.replace(' ', '_')}_{h}"

def main():
    if not os.path.exists(INPUT_GRAPH): return
    with open(INPUT_GRAPH, 'r') as f: graph = json.load(f)
    with open(INPUT_CANONICAL, 'r') as f: canonicals = json.load(f)
    with open(INPUT_RESOLVED, 'r') as f: resolved_chunks = json.load(f)

    nodes = {n["id"]: n for n in graph["nodes"]}
    edges = graph["edges"]
    
    stats = {"new_entities": 0, "mentions": 0}
    
    # Add Canonical Entity Nodes
    for ent in canonicals:
        eid = generate_id(ent["canonical_name"], ent["type"])
        if eid not in nodes:
            nodes[eid] = {
                "id": eid,
                "label": ent["type"],
                "properties": {
                    "name": ent["canonical_name"],
                    "aliases": ent["aliases"],
                    "mention_count": ent["mention_count"]
                }
            }
            stats["new_entities"] += 1

    # Add MENTIONS Edges
    for chunk in resolved_chunks:
        cid = chunk["chunk_id"]
        for ent in chunk["entities"]:
            eid = generate_id(ent["name"], ent["type"])
            if eid in nodes:
                edges.append({"from": cid, "to": eid, "type": "MENTIONS"})
                stats["mentions"] += 1
        
        # Add Semantic Relationships
        for rel in chunk["relationships"]:
            sid = generate_id(rel["from"], "Entity") # Try Entity first
            tid = generate_id(rel["to"], "Entity")
            
            # Find actual IDs if type was different
            for nid, n in nodes.items():
                if n["properties"].get("name") == rel["from"]: sid = nid
                if n["properties"].get("name") == rel["to"]: tid = nid
                
            if sid in nodes and tid in nodes:
                edges.append({"from": sid, "to": tid, "type": rel["type"]})

    with open(OUTPUT_ENRICHED, 'w') as f: 
        json.dump({"metadata": graph["metadata"], "nodes": list(nodes.values()), "edges": edges}, f, indent=2)
    with open(OUTPUT_REPORT, 'w') as f: json.dump(stats, f, indent=2)
    print(f"Construction complete. Added {stats['new_entities']} entities and {stats['mentions']} mentions.")

if __name__ == "__main__": main()
