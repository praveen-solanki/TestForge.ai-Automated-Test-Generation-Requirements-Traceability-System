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

def run():
    # Part 1: Standard Canonicalization
    entities = driver.run_query("MATCH (e:Entity) RETURN e")
    # Convert Neo4j Node objects to mutable dictionaries
    entity_data = [dict(e['e']) for e in entities]
    
    print(f"Fetching embeddings for {len(entity_data)} entities in parallel...")
    def set_emb(e):
        # print(f"Fetching emb for: {e['name']}")
        e['embedding'] = get_embeddings(e['name'])
        return e

    with ThreadPoolExecutor(max_workers=4) as executor:
        entity_data = list(executor.map(set_emb, entity_data))
    print("Embeddings fetched.")

    merged = set()
    print(f"Comparing {len(entity_data)} entities for similarity...")
    for i in range(len(entity_data)):
        if i % 20 == 0: print(f"Comparing entity {i}/{len(entity_data)}...")
        if entity_data[i]['id'] in merged: continue
        for j in range(i + 1, len(entity_data)):
            if entity_data[j]['id'] in merged: continue
            
            sim = cosine_similarity(entity_data[i]['embedding'], entity_data[j]['embedding'])
            if sim >= config.SEMANTIC_THRESHOLD:
                # Merge j into i
                e_i = entity_data[i]
                e_j = entity_data[j]
                
                # Keep longer name
                name_i = e_i.get('name', '')
                name_j = e_j.get('name', '')
                
                if len(name_j) > len(name_i):
                    new_name = name_j
                else:
                    new_name = name_i
                
                aliases = list(set(e_i.get('aliases', []) + e_j.get('aliases', []) + [name_i, name_j]))
                aliases = [a for a in aliases if a] # Remove empty strings
                
                driver.upsert_node("Entity", {"id": e_i['id']}, {"name": new_name, "aliases": aliases})
                
                # Redirect edges (Cypher)
                driver.run_query(
                    "MATCH (a)-[r]->(old:Entity {id: $old_id}) "
                    "MATCH (new:Entity {id: $new_id}) "
                    "MERGE (a)-[r2:MENTIONS]->(new) " # Assuming MENTIONS is the main inbound edge type
                    "SET r2 += properties(r) "
                    "DELETE r",
                    {"old_id": e_j['id'], "new_id": e_i['id']}
                )
                driver.run_query("MATCH (e:Entity {id: $old_id}) DELETE e", {"old_id": e_j['id']})
                merged.add(e_j['id'])

    # Part 2: Code-vocabulary grounded canonicalization
    print("Starting Part 2: Code-vocabulary grounded canonicalization...")
    functions = driver.run_query("MATCH (fn:Function) WHERE fn.llm_summary IS NOT NULL AND fn.llm_summary <> '' RETURN fn")
    if not functions:
        print("WARNING: No Function nodes found. Skipping Stage 3 Part 2.")
        return

    requirements = driver.run_query("MATCH (r:Requirement) RETURN r")
    entities = driver.run_query("MATCH (e:Entity) RETURN e")

    print(f"Grounding {len(functions)} functions against {len(requirements)} requirements and {len(entities)} entities...")
    for f_idx, f_record in enumerate(functions):
        if f_idx % 10 == 0: print(f"Processing function {f_idx}/{len(functions)}...")
        fn = dict(f_record['fn'])
        f_emb = get_embeddings(fn.get('llm_summary', ''))
        
        # Ground requirements
        for r_record in requirements:
            req = dict(r_record['r'])
            if not req.get('baseline_embedding'): continue
            
            sim = cosine_similarity(f_emb, req['baseline_embedding'])
            if sim >= config.IDENTITY_GROUNDING_THRESHOLD:
                driver.upsert_edge(fn['id'], req['id'], "IMPLEMENTS", {
                    "similarity": sim,
                    "method": "identity",
                    "confidence": sim,
                    "created_at": datetime.datetime.now().isoformat()
                })
                driver.upsert_node("Requirement", {"id": req['id']}, {"grounded": True})
                # Store baseline embedding for the function too for drift detection
                driver.upsert_node("Function", {"id": fn['id']}, {"baseline_embedding": f_emb})

        # Ground entities
        for e_record in entities:
            ent = dict(e_record['e'])
            # Compare function name + summary against entity name + aliases
            fn_name = fn.get('name', 'Unknown')
            ent_name = ent.get('name', 'Unknown')
            text_f = f"{fn_name} {fn.get('llm_summary', '')}"
            text_e = f"{ent_name} {' '.join(ent.get('aliases', []))}"
            
            e_emb = get_embeddings(text_e)
            f_text_emb = get_embeddings(text_f)
            
            sim = cosine_similarity(f_text_emb, e_emb)
            if sim >= config.IDENTITY_GROUNDING_THRESHOLD:
                new_aliases = list(set(ent.get('aliases', []) + [fn_name]))
                driver.upsert_node("Entity", {"id": ent['id']}, {
                    "code_grounded": True,
                    "aliases": new_aliases
                })
