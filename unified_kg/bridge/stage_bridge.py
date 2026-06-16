import re
import requests
import numpy as np
import datetime
from neo4j_driver import driver
import config

def get_embeddings(text):
    try:
        response = requests.post(config.OLLAMA_URL, json={"model": config.OLLAMA_MODEL, "prompt": text})
        return response.json()['embedding']
    except:
        return []

def cosine_similarity(v1, v2):
    if not v1 or not v2: return 0.0
    return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))

from concurrent.futures import ThreadPoolExecutor

def process_bridge_pair(req, fn, req_tokens):
    # Check if already connected (e.g. by identity)
    existing = driver.run_query(
        "MATCH (fn:Function {id: $fid})-[r:IMPLEMENTS]->(req:Requirement {id: $rid}) RETURN r",
        {"fid": fn['id'], "rid": req['id']}
    )
    if existing: return None
    
    f_emb = get_embeddings(fn.get('llm_summary', ''))
    req_emb = req.get('baseline_embedding')
    sim = cosine_similarity(req_emb, f_emb)
    
    # Keyword matching
    fn_name_tokens = set(fn['name'].lower().split('_'))
    overlap = req_tokens & fn_name_tokens
    
    boosted = False
    final_sim = sim
    if overlap and sim >= (config.SIMILARITY_GROUNDING_THRESHOLD - 0.1):
        boosted = True
        final_sim = max(sim, config.SIMILARITY_GROUNDING_THRESHOLD) 

    if final_sim >= config.SIMILARITY_GROUNDING_THRESHOLD:
        return {
            "fn_id": fn['id'],
            "req_id": req['id'],
            "props": {
                "similarity": final_sim,
                "method": "similarity",
                "confidence": final_sim,
                "created_at": datetime.datetime.now().isoformat(),
                "keyword_boosted": boosted
            }
        }
    return None

def run():
    requirements_recs = driver.run_query("MATCH (r:Requirement {grounded: false}) RETURN r")
    functions_recs = driver.run_query("MATCH (fn:Function) WHERE fn.llm_summary IS NOT NULL AND fn.llm_summary <> '' RETURN fn")
    
    requirements = [dict(r['r']) for r in requirements_recs]
    functions = [dict(f['fn']) for f in functions_recs]
    
    if not requirements or not functions:
        print("No requirements or functions available for bridging.")
        return

    # Pre-tokenize requirements
    stopwords = {'the', 'a', 'an', 'and', 'or', 'if', 'is', 'are', 'must', 'should', 'shall', 'to', 'for', 'with'}
    req_token_map = {}
    for req in requirements:
        desc_lower = req['description'].lower()
        req_token_map[req['id']] = {t for t in re.findall(r'\w+', desc_lower) if t not in stopwords}

    tasks = []
    for req in requirements:
        for fn in functions:
            tasks.append((req, fn, req_token_map[req['id']]))

    print(f"Processing {len(tasks)} cross-track pairs for bridging in parallel...")
    
    with ThreadPoolExecutor(max_workers=16) as executor:
        results = list(executor.map(lambda p: process_bridge_pair(*p), tasks))
    
    count = 0
    for res in results:
        if res:
            driver.upsert_edge(res['fn_id'], res['req_id'], "IMPLEMENTS", res['props'])
            count += 1
    
    print(f"Bridging complete. Created {count} IMPLEMENTS edges.")

