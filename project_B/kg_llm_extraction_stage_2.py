import json
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Import centralized configuration
try:
    from config import (LLM_API_URL, DEFAULT_LLM_MODEL, PARALLEL_WORKERS)
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import (LLM_API_URL, DEFAULT_LLM_MODEL, PARALLEL_WORKERS)

# --- CONFIGURATION ---
MODEL_NAME = DEFAULT_LLM_MODEL

# These will be overridden by the pipeline or set via environment/args if run standalone
INPUT_GRAPH = os.path.join(os.getcwd(), "stage_1_graph.json")
OUTPUT_FILE = os.path.join(os.getcwd(), "stage_2_raw_extractions.json")

STOP_WORDS = {"unknown", "none", "n/a", "null", "undefined", "status", "page", "document"}

# --- Call Counter ---
llm_call_count = 0
counter_lock = threading.Lock()

def increment_counter():
    global llm_call_count
    with counter_lock:
        llm_call_count += 1

# --- Global Session for Connection Pooling ---
# This is critical for high concurrency against external APIs to prevent port exhaustion
session = requests.Session()
retries = Retry(total=3, backoff_factor=0.5, status_forcelist=[ 500, 502, 503, 504 ])
# Ensure the connection pool is large enough to handle the PARALLEL_WORKERS
adapter = HTTPAdapter(pool_connections=PARALLEL_WORKERS, pool_maxsize=PARALLEL_WORKERS, max_retries=retries)
session.mount('http://', adapter)
session.mount('https://', adapter)

def build_chunk_contexts(graph_path):
    """
    Ingests graph.json and returns a list of chunks with their pre-resolved
    structural context (Section, Subsection) and IDs.
    """
    print(f"Ingesting structural nodes from {graph_path}...")
    with open(graph_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    nodes_map = {n["id"]: n for n in data.get("nodes", [])}
    edges = data.get("edges", [])
    
    # Mapping: chunk_id -> parent_id
    child_to_parent = {}
    for edge in edges:
        if edge["type"] == "CONTAINS_CHUNK":
            child_to_parent[edge["to"]] = edge["from"]
            
    doc_name = data.get("metadata", {}).get("source_document", "Unknown")
    
    chunk_list = []
    for nid, node in nodes_map.items():
        if node["label"] == "Chunk":
            parent_id = child_to_parent.get(nid)
            section_title = None
            subsection_title = None
            
            if parent_id:
                parent_node = nodes_map.get(parent_id)
                if parent_node["label"] == "Subsection":
                    subsection_title = parent_node["properties"].get("title")
                    # Find Subsection's Section
                    for edge in edges:
                        if edge["to"] == parent_id and edge["type"] == "HAS_SUBSECTION":
                            sec_node = nodes_map.get(edge["from"])
                            if sec_node: section_title = sec_node["properties"].get("title")
                elif parent_node["label"] == "Section":
                    section_title = parent_node["properties"].get("title")

            chunk_list.append({
                "id": nid,
                "body": node["properties"].get("body", ""),
                "page": node["properties"].get("page"),
                "type": node["properties"].get("type"),
                "context": {
                    "document": doc_name,
                    "section": section_title,
                    "subsection": subsection_title
                }
            })
    return chunk_list

def call_llm(system_prompt, user_message, retry=True):
    increment_counter()
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "temperature": 0.0,
        "max_tokens": 2048,
        "response_format": {"type": "json_object"}
    }
    try:
        response = session.post(LLM_API_URL, headers=headers, json=payload, timeout=300)
        response.raise_for_status()
        raw_resp = response.json()["choices"][0]["message"]["content"]
        # Handle potential markdown wrapping
        json_match = re.search(r'\{.*\}', raw_resp, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
        return json.loads(raw_resp)
    except Exception as e:
        if retry:
            print(f"      [vLLM] Retry triggered: {e}")
            return call_llm(system_prompt, user_message, retry=False)
        return None

def process_chunk(chunk):
    ctx = chunk["context"]
    print(f"  [LLM] Processing Chunk {chunk['id'][:8]} (Page {chunk['page']})...")
    
    system_prompt = (
        "You are a technical knowledge extraction engine. Extract technical entities (tools, services, principles) "
        "and their functional relationships from the text. Use UPPER_SNAKE_CASE for relationships.\n"
        "Return ONLY raw JSON: {\"entities\": [...], \"relationships\": [...]}"
    )
    user_message = f"Document: {ctx['document']}\nSection: {ctx['section']}\nSubsection: {ctx['subsection']}\nText:\n{chunk['body']}"
    
    extraction = call_llm(system_prompt, user_message) or {"entities": [], "relationships": []}
    
    # 1. Clean Entities
    clean_entities = []
    entity_names = set()
    for ent in extraction.get("entities", []):
        if isinstance(ent, dict):
            name = str(ent.get("name", "")).strip()
            etype = ent.get("type", "Entity")
        else:
            name = str(ent).strip()
            etype = "Entity"
            
        if name.lower() not in STOP_WORDS and len(name) > 1:
            clean_entities.append({"name": name, "type": etype})
            entity_names.add(name.lower())
    
    # 2. Clean Relationships
    valid_rels = []
    for rel in extraction.get("relationships", []):
        if isinstance(rel, dict):
            f, t = str(rel.get("from", "")), str(rel.get("to", ""))
            if f.lower() in entity_names and t.lower() in entity_names:
                valid_rels.append({"from": f, "to": t, "type": rel.get("type", "RELATED_TO").upper()})
            
    return {
        "chunk_id": chunk["id"],
        "document": ctx["document"],
        "section": ctx["section"],
        "subsection": ctx["subsection"],
        "chunk_type": chunk["type"],
        "page": chunk["page"],
        "entities": clean_entities,
        "relationships": valid_rels
    }

def main():
    if not os.path.exists(INPUT_GRAPH):
        print(f"Error: {INPUT_GRAPH} missing.")
        return

    chunks = build_chunk_contexts(INPUT_GRAPH)
    results = []
    print(f"Starting extraction for {len(chunks)} chunks with model: {MODEL_NAME}...")
    
    with ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
        futures = {executor.submit(process_chunk, c): c for c in chunks}
        for future in as_completed(futures):
            try:
                res = future.result()
                results.append(res)
            except Exception as e:
                print(f"    [ERROR] Unexpected failure: {e}")
                
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print(f"Extraction complete. Results saved to {OUTPUT_FILE}")
    print(f"Total LLM calls in Stage 2: {llm_call_count}")

if __name__ == "__main__":
    main()
