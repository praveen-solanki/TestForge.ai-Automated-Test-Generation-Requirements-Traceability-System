import json
import os
import requests
import re
from collections import Counter
import threading

# Import centralized configuration
try:
    from config import (LLM_API_URL, ENTITY_RESOLUTION_MODEL)
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import (LLM_API_URL, ENTITY_RESOLUTION_MODEL)

MODEL_NAME = ENTITY_RESOLUTION_MODEL

# These will be overridden by the pipeline or set via environment/args if run standalone
INPUT_EXTRACTIONS = os.path.join(os.getcwd(), "stage_2_raw_extractions.json")
INPUT_GRAPH = os.path.join(os.getcwd(), "stage_1_graph.json")
OUTPUT_CANONICAL = os.path.join(os.getcwd(), "stage_3_canonical_entities.json")
OUTPUT_RESOLVED = os.path.join(os.getcwd(), "stage_3_resolved_extractions.json")

# --- Call Counter ---
llm_call_count = 0
counter_lock = threading.Lock()

def increment_counter():
    global llm_call_count
    with counter_lock:
        llm_call_count += 1

def load_abbrev(graph_path):
    abbrev = {}
    if not os.path.exists(graph_path): return abbrev
    with open(graph_path, 'r') as f:
        data = json.load(f)
    for n in data["nodes"]:
        if n["label"] == "Chunk" and "[Subsection: Abbreviations]" in n["properties"].get("embed_text", ""):
            body = n["properties"]["body"]
            for s, f in re.findall(r'\|\s*([^\|]+?)\s*\|\s*([^\|]+?)\s*\|', body):
                if s.strip() != "---": abbrev[s.strip().lower()] = f.strip()
            for s, f in re.findall(r'-\s+([A-Z0-9/]+)\s+(.+)', body):
                abbrev[s.strip().lower()] = f.strip()
    return abbrev

def normalize(name, abbrev):
    name = name.strip().lower()
    name = re.sub(r'\b(the|a|an)\b', '', name).strip()
    return abbrev.get(name, name)

def resolve_type(types):
    """Specific types win over generic ones."""
    if not types: return "Entity"
    counts = Counter(types)
    generic = {"entity", "concept", "thing", "object", "item", "unknown"}
    # Filter and sort
    scored_types = []
    for t, count in counts.items():
        score = count
        if t.lower() in generic: score -= 50
        if len(t) > 3: score += 5
        if " " in t: score += 10
        scored_types.append((t, score))
    scored_types.sort(key=lambda x: x[1], reverse=True)
    return scored_types[0][0]

def call_merge_llm(entity_list):
    increment_counter()
    prompt = f"Merge these technical concepts into canonical forms. Return JSON object with 'merge_map': {{'original': 'canonical'}}: {entity_list[:100]}"
    
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.0,
        "response_format": {"type": "json_object"}
    }
    try:
        resp = requests.post(LLM_API_URL, headers=headers, json=payload, timeout=300)
        resp.raise_for_status()
        raw_resp = resp.json()["choices"][0]["message"]["content"]
        # Handle potential markdown wrapping
        json_match = re.search(r'\{.*\}', raw_resp, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0)).get("merge_map", {})
        return json.loads(raw_resp).get("merge_map", {})
    except Exception as e:
        print(f"      [vLLM] Merge failed: {e}")
        return {}


def main():
    if not os.path.exists(INPUT_EXTRACTIONS): return
    abbrev = load_abbrev(INPUT_GRAPH)
    with open(INPUT_EXTRACTIONS, 'r') as f: raw_data = json.load(f)
    
    entity_metadata = {} # canonical -> {types, pages, aliases}
    
    print(f"Resolving entities from {len(raw_data)} extractions...")
    
    # First pass: Normalize and group
    grouped_entities = {} # norm_name -> list of original names
    for chunk in raw_data:
        for ent in chunk["entities"]:
            oname = ent["name"]
            nname = normalize(oname, abbrev)
            if nname not in grouped_entities: grouped_entities[nname] = []
            grouped_entities[nname].append(oname)
            
            if nname not in entity_metadata:
                entity_metadata[nname] = {"types": [], "pages": set(), "aliases": set()}
            entity_metadata[nname]["types"].append(ent["type"])
            entity_metadata[nname]["pages"].add(chunk["page"])
            entity_metadata[nname]["aliases"].add(oname)

    # Second pass: LLM merging for clusters
    norms = sorted(list(grouped_entities.keys()))
    final_merge_map = {} # original_norm -> canonical_norm
    
    # Chunking for LLM
    batch_size = 50
    for i in range(0, len(norms), batch_size):
        batch = norms[i:i+batch_size]
        print(f"  Batch {i//batch_size + 1}: Resolving {len(batch)} names...")
        mmap = call_merge_llm(batch)
        for k, v in mmap.items():
            if k in norms: final_merge_map[k] = v

    # Final consolidation
    canonical_entities = []
    canonical_lookup = {} # original_norm -> final_canonical
    
    for norm in norms:
        target = final_merge_map.get(norm, norm)
        if target not in canonical_lookup:
            # First time seeing this canonical name
            canonical_lookup[target] = target
            # In a real system, we'd merge metadata here
            
    # Resolve extractions
    resolved_extractions = []
    for chunk in raw_data:
        new_ents = []
        ent_map = {} # old_name -> new_canonical
        for ent in chunk["entities"]:
            norm = normalize(ent["name"], abbrev)
            canon = final_merge_map.get(norm, norm)
            ent_map[ent["name"]] = canon
            new_ents.append({"name": canon, "type": ent["type"]})
            
        new_rels = []
        for rel in chunk["relationships"]:
            f = ent_map.get(rel["from"], rel["from"])
            t = ent_map.get(rel["to"], rel["to"])
            new_rels.append({"from": f, "to": t, "type": rel["type"]})
            
        resolved_extractions.append({
            **chunk,
            "entities": new_ents,
            "relationships": new_rels
        })

    # Save Canonical List
    output_canonical = []
    for norm, meta in entity_metadata.items():
        canon = final_merge_map.get(norm, norm)
        # We only keep one entry per canonical name
        if norm == canon:
            output_canonical.append({
                "canonical_name": canon,
                "type": resolve_type(meta["types"]),
                "pages": sorted(list(meta["pages"])),
                "aliases": sorted(list(meta["aliases"])),
                "mention_count": len(meta["pages"])
            })

    with open(OUTPUT_CANONICAL, 'w') as f: json.dump(output_canonical, f, indent=2)
    with open(OUTPUT_RESOLVED, 'w') as f: json.dump(resolved_extractions, f, indent=2)
    print(f"Stage 3 complete. Canonical: {len(output_canonical)}")
    print(f"Total LLM calls in Stage 3: {llm_call_count}")

if __name__ == "__main__":
    main()
