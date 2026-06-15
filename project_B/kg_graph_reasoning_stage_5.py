import json
import os
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import hashlib
import numpy as np
import re
from collections import Counter
from itertools import combinations
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Import centralized configuration
try:
    from config import (LLM_API_URL, OLLAMA_EMBED_URL, DEFAULT_LLM_MODEL, EMBEDDING_MODEL, 
                        SEMANTIC_THRESHOLD, PARALLEL_WORKERS, STAGE_4_ENRICHED, STAGE_5_REPORT)
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import (LLM_API_URL, OLLAMA_EMBED_URL, DEFAULT_LLM_MODEL, EMBEDDING_MODEL, 
                        SEMANTIC_THRESHOLD, PARALLEL_WORKERS, STAGE_4_ENRICHED, STAGE_5_REPORT)

MODEL_NAME = DEFAULT_LLM_MODEL

# These will be overridden by the pipeline or set via environment/args if run standalone
INPUT_GRAPH = os.path.join(os.getcwd(), STAGE_4_ENRICHED)
OUTPUT_GRAPH = os.path.join(os.getcwd(), STAGE_4_ENRICHED)
OUTPUT_REPORT = os.path.join(os.getcwd(), STAGE_5_REPORT)

# --- Call Counter ---
llm_call_count = 0
counter_lock = threading.Lock()

def increment_counter():
    global llm_call_count
    with counter_lock:
        llm_call_count += 1

# --- Global Session for Connection Pooling ---
session = requests.Session()
retries = Retry(total=3, backoff_factor=0.5, status_forcelist=[ 500, 502, 503, 504 ])
adapter = HTTPAdapter(pool_connections=PARALLEL_WORKERS, pool_maxsize=PARALLEL_WORKERS, max_retries=retries)
session.mount('http://', adapter)
session.mount('https://', adapter)

def get_embedding(text):
    """Fetches embedding from Ollama."""
    try:
        resp = session.post(OLLAMA_EMBED_URL, json={"model": EMBEDDING_MODEL, "prompt": text}, timeout=60)
        return np.array(resp.json()["embedding"])
    except Exception as e:
        print(f"      [Embedding Error] {e}")
        return None

def cosine_similarity(v1, v2):
    if v1 is None or v2 is None: return 0.0
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

def call_gap_bridge_llm(pair):
    increment_counter()
    ent_a, ent_b, section_title = pair
    prompt = f"Technical relationship between {ent_a['properties'].get('name', 'Unknown')} and {ent_b['properties'].get('name', 'Unknown')} in section {section_title}? Return JSON: relationship (VERB_PHRASE), direction (AtoB/BtoA), confidence (0-1). null if none."
    
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.0,
        "max_tokens": 1024,
        "response_format": {"type": "json_object"}
    }
    try:
        resp = session.post(LLM_API_URL, headers=headers, json=payload, timeout=120)
        resp.raise_for_status()
        raw_resp = resp.json()["choices"][0]["message"]["content"]
        # Handle potential markdown wrapping
        json_match = re.search(r'\{.*\}', raw_resp, re.DOTALL)
        if json_match:
            return {"a": ent_a, "b": ent_b, "res": json.loads(json_match.group(0))}
        return {"a": ent_a, "b": ent_b, "res": json.loads(raw_resp)}
    except: 
        return None

def main():
    if not os.path.exists(INPUT_GRAPH): return
    with open(INPUT_GRAPH, 'r') as f: graph = json.load(f)
    nodes = {n["id"]: n for n in graph["nodes"]}
    edges = graph["edges"]
    
    # Context Mapping
    section_to_ents = {} # title -> set(ids)
    ent_to_chunks = {} # id -> set(chunk_ids)
    
    unique_entities = set()

    for e in edges:
        if e["type"] == "MENTIONS":
            eid, cid = e["to"], e["from"]
            if eid not in ent_to_chunks: ent_to_chunks[eid] = set()
            ent_to_chunks[eid].add(cid)
            
            # Find Section
            for e2 in edges:
                if e2["to"] == cid and e2["type"] == "CONTAINS_CHUNK":
                    # parent of chunk
                    parent = nodes.get(e2["from"])
                    stitle = "Document"
                    if parent["label"] == "Subsection":
                        # find subsection parent
                        for e3 in edges:
                            if e3["to"] == parent["id"] and e3["type"] == "HAS_SUBSECTION":
                                stitle = nodes[e3["from"]]["properties"].get("title", "Section")
                    elif parent["label"] == "Section":
                        stitle = parent["properties"].get("title", "Section")
                        
                    if stitle not in section_to_ents: section_to_ents[stitle] = set()
                    section_to_ents[stitle].add(eid)
                    unique_entities.add(eid)

    print(f"Graph Reasoning: Bridging gaps for {len(unique_entities)} entities across {len(section_to_ents)} sections...")
    
    # Pruning & Candidate Generation
    candidates = []
    for section, e_ids in section_to_ents.items():
        if len(e_ids) < 2: continue
        
        # Pre-cache embeddings for this section
        node_list = [nodes[eid] for eid in e_ids]
        embeds = {n["id"]: get_embedding(n["properties"].get("name", "Unknown")) for n in node_list}
        
        for n1, n2 in combinations(node_list, 2):
            sim = cosine_similarity(embeds[n1["id"]], embeds[n2["id"]])
            if sim > SEMANTIC_THRESHOLD:
                # Check if edge already exists
                exists = False
                for e in edges:
                    if (e["from"] == n1["id"] and e["to"] == n2["id"]) or (e["from"] == n2["id"] and e["to"] == n1["id"]):
                        exists = True
                        break
                if not exists:
                    candidates.append((n1, n2, section))

    print(f"  Found {len(candidates)} high-similarity candidate pairs. Validating with LLM...")
    
    new_edges = []
    with ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
        futures = [executor.submit(call_gap_bridge_llm, c) for c in candidates]
        for future in as_completed(futures):
            res = future.result()
            if res and res["res"] and res["res"].get("relationship"):
                r = res["res"]
                if r["confidence"] > 0.5:
                    f_id, t_id = res["a"]["id"], res["b"]["id"]
                    if r["direction"] == "BtoA": f_id, t_id = t_id, f_id
                    
                    new_edges.append({
                        "from": f_id,
                        "to": t_id,
                        "type": r["relationship"].upper().replace(" ", "_"),
                        "properties": {"confidence": r["confidence"], "reason": "semantic_inference", "section": res["res"].get("section")}
                    })

    # Update Graph
    graph["edges"].extend(new_edges)
    with open(OUTPUT_GRAPH, 'w') as f: json.dump(graph, f, indent=2)
    
    # Save Report
    report = {
        "candidates_scanned": len(candidates),
        "inferred_edges": len(new_edges),
        "edges_summary": [f"{e['from']} -> {e['type']} -> {e['to']}" for e in new_edges]
    }
    with open(OUTPUT_REPORT, 'w') as f: json.dump(report, f, indent=2)
    
    print(f"Stage 5 complete. Inferred {len(new_edges)} semantic relationships.")
    print(f"Total LLM calls in Stage 5: {llm_call_count}")

if __name__ == "__main__":
    main()
