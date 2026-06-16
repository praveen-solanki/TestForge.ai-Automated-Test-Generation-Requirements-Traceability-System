import requests
import json
from neo4j_driver import driver
import config

def get_embeddings(text):
    try:
        response = requests.post(config.OLLAMA_URL, json={"model": config.OLLAMA_MODEL, "prompt": text})
        return response.json()['embedding']
    except:
        return []

def extract_requirements(chunk_body):
    prompt = f"""System: You are a requirements analyst. Extract all explicit and implicit requirements
from the following specification text. For each requirement return a JSON object with:
req_id (auto-generate as REQ-{{3-digit-zero-padded sequential number}}),
description (one sentence, active voice),
priority ("High" | "Medium" | "Low" based on language like "shall", "should", "may"),
source ("extracted").

Return ONLY a JSON array of requirement objects. No preamble, no markdown fences.

Text: {chunk_body}
"""
    try:
        response = requests.post(
            config.VLLM_URL,
            json={
                "model": config.VLLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0
            },
            timeout=60
        )
        # Handle potential markdown fences if LLM ignores instruction
        txt = response.json()['choices'][0]['message']['content'].strip()
        if txt.startswith("```json"):
            txt = txt[7:-3].strip()
        elif txt.startswith("```"):
            txt = txt[3:-3].strip()
        return json.loads(txt)
    except Exception as e:
        print(f"Error extracting requirements: {e}")
        return []

def extract_entities(chunk_body):
    prompt = f"""System: You are a technical analyst. Identify named technical concepts, services, protocols, and components from the following text.
Return a JSON array of objects with: name, category (service, protocol, concept, component), confidence (float 0-1).

Text: {chunk_body}
"""
    try:
        response = requests.post(
            config.VLLM_URL,
            json={
                "model": config.VLLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0
            },
            timeout=60
        )
        txt = response.json()['choices'][0]['message']['content'].strip()
        if txt.startswith("```json"):
            txt = txt[7:-3].strip()
        elif txt.startswith("```"):
            txt = txt[3:-3].strip()
        return json.loads(txt)
    except:
        return []

from concurrent.futures import ThreadPoolExecutor

def process_chunk(chunk, req_counter_start):
    """Worker function to extract data from a single chunk."""
    body = chunk['body']
    chunk_id = chunk['id']
    
    # Run extractions
    reqs = extract_requirements(body)
    entities = extract_entities(body)
    
    return {
        "chunk_id": chunk_id,
        "reqs": reqs,
        "entities": entities
    }

def run():
    chunks_records = driver.run_query("MATCH (c:Chunk) RETURN c")
    chunks = [record['c'] for record in chunks_records]
    
    print(f"Processing {len(chunks)} chunks in parallel for extraction...")
    
    # Parallel processing of chunks
    with ThreadPoolExecutor(max_workers=16) as executor:
        results = list(executor.map(lambda c: process_chunk(c, 0), chunks))
    
    req_counter = 1
    for res in results:
        chunk_id = res['chunk_id']
        
        # Process extracted requirements
        for r in res['reqs']:
            rid = f"REQ-{req_counter:03d}"
            req_counter += 1
            
            emb = get_embeddings(r['description'])
            
            driver.upsert_node("Requirement", {"id": f"req:{rid}"}, {
                "req_id": rid,
                "description": r['description'],
                "priority": r.get('priority', 'Medium'),
                "source": "extracted",
                "grounded": False,
                "baseline_embedding": emb
            })
            driver.upsert_edge(f"req:{rid}", chunk_id, "EXTRACTED_FROM", {"confidence": 1.0, "method": "llm_extraction"})

        # Process extracted entities
        for e in res['entities']:
            ent_id = f"entity:{e['name'].lower().replace(' ', '_')}"
            driver.upsert_node("Entity", {"id": ent_id}, {
                "name": e['name'],
                "category": e.get('category', 'concept'),
                "aliases": [e['name']]
            })
            driver.upsert_edge(chunk_id, ent_id, "MENTIONS", {"confidence": e.get('confidence', 1.0)})
    
    print(f"Extraction complete. Total requirements: {req_counter - 1}")
