import requests
import numpy as np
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

def process_entity_pair(e1, e2):
    # Check if any relationship already exists
    existing = driver.run_query(
        "MATCH (e1:Entity {id: $id1})-[r]-(e2:Entity {id: $id2}) RETURN r",
        {"id1": e1['id'], "id2": e2['id']}
    )
    
    if not existing:
        sim = cosine_similarity(e1['embedding'], e2['embedding'])
        if sim >= config.EMBEDDING_SIMILARITY_THRESHOLD:
            return (e1['id'], e2['id'], sim)
    return None

def run():
    entities = driver.run_query("MATCH (e:Entity) RETURN e")
    # Convert to dict and fetch embeddings
    entity_data = [dict(e['e']) for e in entities]
    
    print(f"Fetching embeddings for {len(entity_data)} entities...")
    for e in entity_data:
        e['embedding'] = get_embeddings(e['name'])

    pairs = []
    for i in range(len(entity_data)):
        for j in range(i + 1, len(entity_data)):
            pairs.append((entity_data[i], entity_data[j]))
    
    print(f"Processing {len(pairs)} entity pairs for semantic inference...")
    
    with ThreadPoolExecutor(max_workers=16) as executor:
        results = list(executor.map(lambda p: process_entity_pair(*p), pairs))
    
    for res in results:
        if res:
            e1_id, e2_id, sim = res
            driver.upsert_edge(e1_id, e2_id, "SEMANTIC_INFERENCE", {
                "confidence": sim,
                "method": "embedding_inference"
            })
    
    print("Semantic bridging complete.")
