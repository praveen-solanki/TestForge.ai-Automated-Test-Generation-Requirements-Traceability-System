import subprocess
import hashlib
import os
import requests
import numpy as np
from neo4j_driver import driver
import config
from track2 import stage_a_ast
from track2 import stage_b_callgraph
from track2 import stage_c_summaries

def get_staged_files():
    result = subprocess.run(['git', 'diff', '--name-only', '--cached'], capture_output=True, text=True)
    if result.returncode != 0:
        return []
    return [f for f in result.stdout.splitlines() if f.endswith('.py')]

def compute_similarity(text1, text2):
    try:
        r1 = requests.post(config.OLLAMA_URL, json={"model": config.OLLAMA_MODEL, "prompt": text1})
        r2 = requests.post(config.OLLAMA_URL, json={"model": config.OLLAMA_MODEL, "prompt": text2})
        v1 = r1.json()['embedding']
        v2 = r2.json()['embedding']
        
        return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
    except:
        return 0.0

def run():
    files = get_staged_files()
    if not files:
        return

    for file_path in files:
        if not os.path.exists(file_path): continue
        
        with open(file_path, "rb") as f:
            current_hash = hashlib.sha256(f.read()).hexdigest()
        
        rel_path = os.path.relpath(file_path, start=config.BASE_DIR)
        existing_file = driver.run_query("MATCH (f:File {path: $path}) RETURN f", {"path": rel_path})
        
        if existing_file and existing_file[0]['f']['hash'] == current_hash:
            continue

        # Get old functions for significance check
        old_fns = driver.run_query("MATCH (fn:Function)-[:DEFINED_IN]->(f:File {path: $path}) RETURN fn", {"path": rel_path})
        old_lineage = {fn['fn']['id']: fn['fn']['lineage_id'] for fn in old_fns}

        # Re-run AST and Callgraph for this file
        new_fns_data = stage_a_ast.extract_ast(file_path)
        stage_b_callgraph.run()

        new_lineage = {fn['id']: fn['lineage_id'] for fn in new_fns_data}
        
        # Significance check
        changed_count = 0
        for fid, lid in new_lineage.items():
            if fid not in old_lineage or old_lineage[fid] != lid:
                changed_count += 1
        
        if old_lineage and (changed_count / len(old_lineage)) > config.CHANGE_SIGNIFICANCE_THRESHOLD:
            print(f"WARNING: Significant code restructure detected in {file_path}. Recommend re-running Stage 3 canonicalization.")

        # Drift detection
        for fn_data in new_fns_data:
            fid = fn_data['id']
            if fid in old_lineage and old_lineage[fid] != fn_data['lineage_id']:
                # Function logic changed
                # Check for IMPLEMENTS edge
                edges = driver.run_query(
                    "MATCH (fn:Function {id: $fid})-[r:IMPLEMENTS]->(req:Requirement) RETURN r, req",
                    {"fid": fid}
                )
                
                for record in edges:
                    impl = record['r']
                    req = record['req']
                    
                    # Update summary and check drift
                    new_summary = stage_c_summaries.get_llm_summary(fn_data)
                    if new_summary:
                        driver.upsert_node("Function", {"id": fid}, {"llm_summary": new_summary})
                        
                        if req.get('baseline_embedding'):
                            new_sim = compute_similarity(new_summary, req['description'])
                            old_sim = impl['similarity']
                            
                            if (old_sim - new_sim) > 0.15:
                                driver.run_query(
                                    "MATCH (fn:Function {id: $fid})-[r:IMPLEMENTS]->(req:Requirement {id: $req_id}) "
                                    "SET r.drift_flagged = true, r.drift_delta = $delta",
                                    {"fid": fid, "req_id": req['id'], "delta": old_sim - new_sim}
                                )

if __name__ == "__main__":
    run()
