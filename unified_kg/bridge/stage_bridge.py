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

def run():
    requirements = driver.run_query("MATCH (r:Requirement {grounded: false}) RETURN r")
    functions = driver.run_query("MATCH (fn:Function) WHERE fn.llm_summary IS NOT NULL AND fn.llm_summary <> '' RETURN fn")
    
    for r_record in requirements:
        req = r_record['r']
        req_emb = req.get('baseline_embedding')
        if not req_emb: continue
        
        req_desc_lower = req['description'].lower()
        # Remove stopwords (simplified)
        stopwords = {'the', 'a', 'an', 'and', 'or', 'if', 'is', 'are', 'must', 'should', 'shall', 'to', 'for', 'with'}
        req_tokens = {t for t in re.findall(r'\w+', req_desc_lower) if t not in stopwords}

        for f_record in functions:
            fn = f_record['fn']
            
            # Check if already connected (e.g. by identity)
            existing = driver.run_query(
                "MATCH (fn:Function {id: $fid})-[r:IMPLEMENTS]->(req:Requirement {id: $rid}) RETURN r",
                {"fid": fn['id'], "rid": req['id']}
            )
            if existing: continue
            
            f_emb = get_embeddings(fn['llm_summary'])
            sim = cosine_similarity(req_emb, f_emb)
            
            # Keyword matching
            fn_name_tokens = set(fn['name'].lower().split('_'))
            overlap = req_tokens & fn_name_tokens
            
            boosted = False
            final_sim = sim
            if overlap and sim >= (config.SIMILARITY_GROUNDING_THRESHOLD - 0.1):
                boosted = True
                final_sim = max(sim, config.SIMILARITY_GROUNDING_THRESHOLD) # Ensure it meets threshold if boosted

            if final_sim >= config.SIMILARITY_GROUNDING_THRESHOLD:
                props = {
                    "similarity": final_sim,
                    "method": "similarity",
                    "confidence": final_sim,
                    "created_at": datetime.datetime.now().isoformat()
                }
                if boosted:
                    props["keyword_boosted"] = True
                
                driver.upsert_edge(fn['id'], req['id'], "IMPLEMENTS", props)

