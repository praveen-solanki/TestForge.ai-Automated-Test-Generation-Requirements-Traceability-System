import sys
import os
import json
import subprocess
import requests
import shutil
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Header, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add the parent directory to sys.path to import existing modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from neo4j_driver import driver
import query_agent

app = FastAPI(title="UKG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

def get_active_project_metadata():
    metadata_file = os.path.join(config.OUTPUT_DIR, "active_project.json")
    if os.path.exists(metadata_file):
        try:
            with open(metadata_file, "r") as f:
                return json.load(f)
        except:
            pass
    return {
        "project_name": "None",
        "source": "None",
        "loaded_at": "Never",
        "status": "No project loaded"
    }

def check_service(url):
    try:
        res = requests.get(url, timeout=2)
        return "ok"
    except Exception:
        return "error"

@app.get("/api/health")
def health_check():
    neo4j_status = "error"
    try:
        driver.run_query("RETURN 1")
        neo4j_status = "ok"
    except:
        pass
    vllm_status = check_service(config.VLLM_URL.replace("/v1/chat/completions", "/v1/models"))
    ollama_status = check_service(config.OLLAMA_URL.replace("/api/embeddings", "/"))
    return {"neo4j": neo4j_status, "vllm": vllm_status, "ollama": ollama_status, "message": "Health check complete"}

@app.get("/api/active_project")
def get_active_project():
    return get_active_project_metadata()

@app.get("/api/metrics")
def get_metrics():
    try:
        tot_req = driver.run_query("MATCH (r:Requirement) RETURN count(r) as c")[0]['c']
        impl_req = driver.run_query("MATCH (r:Requirement)<-[:IMPLEMENTS]-(:Function) RETURN count(DISTINCT r) as c")[0]['c']
        ghost_req = tot_req - impl_req
        cov_pct = (impl_req / tot_req * 100) if tot_req > 0 else 0.0
        
        tot_func = driver.run_query("MATCH (f:Function) RETURN count(f) as c")[0]['c']
        tot_edges = driver.run_query("MATCH ()-[r]->() RETURN count(r) as c")[0]['c']
        
        test_req = driver.run_query("MATCH (r:Requirement)-[:VERIFIED_BY]->(:TestCase) RETURN count(DISTINCT r) as c")[0]['c']
        test_cov_pct = (test_req / tot_req * 100) if tot_req > 0 else 0.0
        
        drift_count = driver.run_query("MATCH ()-[r:IMPLEMENTS]->() WHERE r.drift_flagged = true RETURN count(r) as c")[0]['c']
        tot_sections = driver.run_query("MATCH (s:Section) RETURN count(s) as c")[0]['c']
        
        metadata = get_active_project_metadata()
                
        return {
            "total_requirements": tot_req,
            "implemented_requirements": impl_req,
            "ghost_requirements": ghost_req,
            "coverage_percentage": round(cov_pct, 1),
            "total_functions": tot_func,
            "total_edges": tot_edges,
            "test_coverage_percentage": round(test_cov_pct, 1),
            "drift_flagged_count": drift_count,
            "total_sections": tot_sections,
            "pipeline_last_run": metadata.get("loaded_at", "Never")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload_pdf")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"filename": file.filename, "local_path": file_path}

@app.get("/api/graph")
def get_graph(node_types: str = "", limit: int = 500, filter_ghost: bool = False, section_id: str = ""):
    limit = min(limit, 2000)
    
    types_filter = ""
    if node_types:
        labels = node_types.split(",")
        types_filter = "WHERE any(l IN labels(n) WHERE l IN " + str(labels) + ")"
        
    query = f"""
    MATCH (n)
    {types_filter}
    RETURN n, labels(n)[0] as label
    LIMIT {limit}
    """
    
    if section_id:
        query = f"""
        MATCH (s:Section {{id: $sid}})-[:CONTAINS_CHUNK]->(c:Chunk)-[:MENTIONS|EXTRACTED_FROM*1..2]-(n)
        {types_filter}
        RETURN DISTINCT n, labels(n)[0] as label
        LIMIT {limit}
        """
        
    if filter_ghost:
        query = f"""
        MATCH (n:Requirement)
        WHERE NOT (n)<-[:IMPLEMENTS]-(:Function)
        RETURN n, 'Requirement' as label
        LIMIT {limit}
        """

    nodes_res = driver.run_query(query, {"sid": section_id})
    
    nodes = []
    node_ids = set()
    for r in nodes_res:
        n = dict(r['n'])
        label = r['label']
        n_id = n.get('id')
        node_ids.add(n_id)
        
        is_ghost = False
        if label == "Requirement":
            impl = driver.run_query("MATCH (:Function)-[:IMPLEMENTS]->(r:Requirement {id: $rid}) RETURN count(r) as c", {"rid": n_id})
            if impl and impl[0]['c'] == 0:
                is_ghost = True
                
        is_drift_flagged = False
        if label == "Function":
            drift = driver.run_query("MATCH (f:Function {id: $fid})-[r:IMPLEMENTS]->() WHERE r.drift_flagged = true RETURN count(r) as c", {"fid": n_id})
            if drift and drift[0]['c'] > 0:
                is_drift_flagged = True

        nodes.append({
            "id": n_id,
            "label": label,
            "name": n.get('name') or n.get('req_id') or n.get('title') or n.get('id') or "Unknown",
            "properties": n,
            "is_ghost": is_ghost,
            "is_drift_flagged": is_drift_flagged
        })
        
    edges = []
    if node_ids:
        edge_query = """
        MATCH (n)-[r]->(m)
        WHERE n.id IN $ids AND m.id IN $ids
        RETURN n.id as source, m.id as target, type(r) as type, r
        """
        edges_res = driver.run_query(edge_query, {"ids": list(node_ids)})
        for e in edges_res:
            edges.append({
                "source": e['source'],
                "target": e['target'],
                "type": e['type'],
                "properties": dict(e['r'])
            })
            
    return {"nodes": nodes, "edges": edges, "total_nodes": len(nodes), "total_edges": len(edges)}

class QueryRequest(BaseModel):
    question: str
    context: List[List[str]] = []

@app.post("/api/query")
def run_query_agent(req: QueryRequest):
    try:
        cypher, err = query_agent.generate_cypher(req.question, req.context)
        if err: return {"answer": "", "cypher_query": "", "raw_results": [], "result_count": 0, "error": err}
        results = driver.run_query(cypher)
        raw_res = [dict(r) for r in results]
        answer = query_agent.format_answer(req.question, results, req.context)
        return {"answer": answer, "cypher_query": cypher, "raw_results": raw_res, "result_count": len(raw_res), "error": None}
    except Exception as e:
        return {"answer": "", "cypher_query": "", "raw_results": [], "result_count": 0, "error": str(e)}

class AnalyzeRequest(BaseModel):
    project_name: str
    github_url: str
    pdf_path: Optional[str] = None

@app.post("/api/analyze_github")
def analyze_github(req: AnalyzeRequest):
    # Check if a pipeline is already running
    status = get_active_project_metadata()
    if status.get("status") == "Running":
        # Check if the process is actually still alive
        # A simple pgrep is better than just relying on the JSON file
        try:
            res = subprocess.check_output(["pgrep", "-f", "run_pipeline_cli.py"])
            if res:
                raise HTTPException(status_code=400, detail="A pipeline analysis is already in progress. Please wait for it to finish.")
        except subprocess.CalledProcessError:
            # Process not found, we can proceed
            pass

    cmd = [
        "python3", os.path.join(config.BASE_DIR, "run_pipeline_cli.py"),
        "--project", req.project_name,
        "--github-url", req.github_url
    ]
    if req.pdf_path:
        cmd.append(".") 
        cmd.append(req.pdf_path)
        
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"status": "started", "project": req.project_name}

@app.get("/api/pipeline_status")
def pipe_status():
    metadata = get_active_project_metadata()
    status_file = os.path.join(config.OUTPUT_DIR, "pipeline_status.json")
    if os.path.exists(status_file):
        with open(status_file, "r") as f:
            st = json.load(f)
            return st.get(metadata["project_name"], {"running": False, "current_stage": "", "progress": 0, "last_completed": "Never", "error": None})
    return {"running": False, "current_stage": "", "progress": 0, "last_completed": "Never", "error": None}

@app.get("/api/sections")
def get_sections():
    sections = driver.run_query("MATCH (s:Section) RETURN s.id as id, s.title as title, s.order as order ORDER BY s.order")
    return {"sections": [dict(s) for s in sections]}

@app.get("/api/function_search")
def func_search(q: str = ""):
    query = "MATCH (f:Function) WHERE toLower(f.name) CONTAINS toLower($q) RETURN f.id as id, f.name as name, f.file as file LIMIT 20"
    functions = driver.run_query(query, {"q": q})
    return {"functions": [dict(f) for f in functions]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9555)
