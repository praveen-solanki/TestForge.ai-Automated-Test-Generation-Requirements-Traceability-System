import requests
import json
from neo4j_driver import driver
import config

def classify_relation(e1, e2, chunk_body):
    prompt = f"""System: You are a system architect. Classify the relationship between two entities found in the same context.
Possible types: ENFORCES, DEPENDS_ON, TRIGGERS, or NONE.

Context: {chunk_body}
Entity 1: {e1['name']}
Entity 2: {e2['name']}

Return a JSON object with: relation (type or "NONE"), confidence (float 0-1).
"""
    try:
        response = requests.post(
            config.VLLM_URL,
            json={
                "model": config.VLLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0
            },
            timeout=30
        )
        txt = response.json()['choices'][0]['message']['content'].strip()
        if txt.startswith("```json"): txt = txt[7:-3].strip()
        elif txt.startswith("```"): txt = txt[3:-3].strip()
        return json.loads(txt)
    except:
        return {"relation": "NONE", "confidence": 0}

from concurrent.futures import ThreadPoolExecutor

def process_pair(record):
    e1, e2, body = record['e1'], record['e2'], record['body']
    rel = classify_relation(e1, e2, body)
    
    if rel['relation'] != "NONE" and rel['confidence'] >= config.SEMANTIC_THRESHOLD:
        return (e1['id'], e2['id'], rel['relation'], rel['confidence'])
    return None

def run():
    # Find UNIQUE entity pairs that share at least one chunk
    # We aggregate the chunk bodies to provide context for the unique pair
    query = """
    MATCH (e1:Entity)<-[:MENTIONS]-(c:Chunk)-[:MENTIONS]->(e2:Entity)
    WHERE e1.id < e2.id
    WITH e1, e2, collect(c.body)[0] as sample_body 
    RETURN e1, e2, sample_body as body
    """
    pairs = driver.run_query(query)
    
    print(f"Optimized: Found {len(pairs)} UNIQUE entity pairs for relation enrichment (Deduplicated from original chunk-based count).")
    
    if not pairs:
        print("No entity pairs found for enrichment.")
        return

    print(f"Processing {len(pairs)} unique pairs in parallel...")
    
    with ThreadPoolExecutor(max_workers=16) as executor:
        results = list(executor.map(process_pair, pairs))
    
    for res in results:
        if res:
            e1_id, e2_id, rel_type, confidence = res
            driver.upsert_edge(e1_id, e2_id, rel_type, {
                "confidence": confidence,
                "method": "llm_classification_deduplicated"
            })
    
    print("Enrichment complete.")
