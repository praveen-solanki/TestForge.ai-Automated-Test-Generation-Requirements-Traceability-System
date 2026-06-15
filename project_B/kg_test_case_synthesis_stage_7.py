import json
import os
import requests
import hashlib
import re
import time
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Import centralized configuration
try:
    from config import (LLM_API_URL, OLLAMA_EMBED_URL, DEFAULT_LLM_MODEL, 
                        EMBEDDING_MODEL, PATH_CLUSTERING_THRESHOLD, 
                        PARALLEL_WORKERS, CHECKPOINT_INTERVAL, 
                        STAGE_6_PATHS, STAGE_7_CASES, STAGE_7_REPORT)
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import (LLM_API_URL, OLLAMA_EMBED_URL, DEFAULT_LLM_MODEL, 
                        EMBEDDING_MODEL, PATH_CLUSTERING_THRESHOLD, 
                        PARALLEL_WORKERS, CHECKPOINT_INTERVAL, 
                        STAGE_6_PATHS, STAGE_7_CASES, STAGE_7_REPORT)

MODEL_NAME = DEFAULT_LLM_MODEL

# These will be overridden by the pipeline or set via environment/args if run standalone
INPUT_PATHS = os.path.join(os.getcwd(), STAGE_6_PATHS)
OUTPUT_TEST_CASES = os.path.join(os.getcwd(), STAGE_7_CASES)
OUTPUT_REPORT = os.path.join(os.getcwd(), STAGE_7_REPORT)

# --- Call Counter ---
llm_call_count = 0
counter_lock = threading.Lock()

def increment_counter():
    global llm_call_count
    with counter_lock:
        llm_call_count += 1

def get_embedding(text):
    """Fetches embedding from Ollama."""
    try:
        resp = requests.post(OLLAMA_EMBED_URL, json={"model": EMBEDDING_MODEL, "prompt": text}, timeout=60)
        return np.array(resp.json()["embedding"])
    except Exception as e:
        print(f"      [Embedding Error] {e}")
        return None

def cosine_similarity(v1, v2):
    if v1 is None or v2 is None: return 0.0
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

def call_synthesis_llm(cluster_paths):
    """
    Takes a list of related paths and synthesizes ONE high-quality test case.
    """
    increment_counter()
    # Use the first path as the primary, but provide others as context
    primary = cluster_paths[0]
    # Reduce supporting paths to 2 to optimize payload and response time
    supporting = [p["human_readable"] for p in cluster_paths[1:3]] 
    
    supporting_str = "\n".join([f"- {s}" for s in supporting]) if supporting else "None"
    
    prompt = (
        "You are a Senior QA Engineer. Generate ONE comprehensive, integrated test case "
        "that validates the following logical technical flows from an HLD.\n\n"
        f"Primary Flow: {primary['human_readable']}\n"
        f"Additional Covered Flows:\n{supporting_str}\n\n"
        f"Module: {primary['source_section']}\n"
        f"Sub-Module: {primary['source_subsection']}\n\n"
        "Return ONLY raw JSON in this exact format:\n"
        "{\n"
        "  \"Test Scenario\": \"<High-level integrated goal>\",\n"
        "  \"Pre-conditions\": \"<Setup required for all flows>\",\n"
        "  \"Test Steps\": \"<Step-by-step validation of the flows>\",\n"
        "  \"Expected Result\": \"<Detailed consolidated outcome>\",\n"
        "  \"Test Data\": \"<Reference data/parameters>\"\n"
        "}"
    )
    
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
        resp = requests.post(LLM_API_URL, headers=headers, json=payload, timeout=240)
        if resp.status_code != 200: return None
        raw = resp.json()["choices"][0]["message"]["content"]
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        return json.loads(match.group(0)) if match else json.loads(raw)
    except:
        return None

def main():
    if not os.path.exists(INPUT_PATHS): 
        print(f"Input paths missing: {INPUT_PATHS}")
        return
        
    with open(INPUT_PATHS, 'r') as f: paths = json.load(f)
    if not paths: 
        print("No paths found to synthesize.")
        return
    
    print(f"Clustering and Synthesizing {len(paths)} test paths...")
    
    # Pre-cache embeddings for clustering
    # We only embed the human readable summary
    path_embeds = []
    print("  Embedding paths...")
    for p in paths:
        path_embeds.append(get_embedding(p["human_readable"]))
        
    # Simple Clustering (Greedy)
    clusters = [] # list of lists of indices
    used = set()
    
    for i in range(len(paths)):
        if i in used: continue
        cluster = [i]
        used.add(i)
        
        for j in range(i + 1, len(paths)):
            if j in used: continue
            sim = cosine_similarity(path_embeds[i], path_embeds[j])
            if sim > PATH_CLUSTERING_THRESHOLD:
                cluster.append(j)
                used.add(j)
        clusters.append(cluster)
        
    print(f"  Formed {len(clusters)} clusters. Synthesizing test cases with model: {MODEL_NAME}...")
    
    final_test_cases = []
    
    with ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
        futures = []
        for c_idx, cluster in enumerate(clusters):
            cluster_paths = [paths[i] for i in cluster]
            futures.append(executor.submit(call_synthesis_llm, cluster_paths))
            
        for i, future in enumerate(as_completed(futures)):
            res = future.result()
            if res:
                # Add unique ID
                tc_id = f"TC_{str(len(final_test_cases)+1).zfill(3)}"
                final_test_cases.append({"TC ID": tc_id, **res})
                
            if (i + 1) % CHECKPOINT_INTERVAL == 0:
                print(f"    Checkpoint: Processed {i+1}/{len(clusters)} clusters...")

    # Save Results
    with open(OUTPUT_TEST_CASES, 'w', encoding='utf-8') as f:
        json.dump(final_test_cases, f, indent=2)
        
    # Save Report
    report = {
        "total_paths": len(paths),
        "total_clusters": len(clusters),
        "test_cases_generated": len(final_test_cases),
        "model_used": MODEL_NAME
    }
    with open(OUTPUT_REPORT, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        
    print(f"Stage 7 complete. Generated {len(final_test_cases)} test cases.")
    print(f"Total LLM calls in Stage 7: {llm_call_count}")

if __name__ == "__main__":
    main()
