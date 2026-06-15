import json
import datetime
import os
from neo4j_driver import driver
import config

def run(fn_id):
    # Multi-hop traversal for affected functions
    query_affected = f"""
    MATCH path = (fn:Function {{id: $fn_id}})-[:CALLS*0..{config.MAX_TRAVERSAL_DEPTH}]->(affected:Function)
    RETURN affected, length(path) as hops
    """
    records = driver.run_query(query_affected, {"fn_id": fn_id})
    
    direct = []
    transitive = []
    affected_reqs = []
    
    seen_reqs = set()

    for r in records:
        aff = r['affected']
        hops = r['hops']
        
        if hops == 0: continue
        if hops == 1: direct.append(aff['id'])
        else: transitive.append(aff['id'])
        
        # Trace to requirements
        query_reqs = """
        MATCH (fn:Function {id: $fid})-[impl:IMPLEMENTS]->(r:Requirement)
        OPTIONAL MATCH (r)<-[:EXTRACTED_FROM]-(c:Chunk)<-[:CONTAINS_CHUNK]-(s:Section)
        RETURN r, s, impl.confidence as confidence, impl.method as method
        """
        req_records = driver.run_query(query_reqs, {"fid": aff['id']})
        
        for rr in req_records:
            req = rr['r']
            sec = rr['s']
            
            final_conf = rr['confidence'] * (config.HOP_DECAY_BASE ** hops)
            if final_conf < 0.3: continue
            
            req_id = req['req_id']
            if req_id not in seen_reqs:
                # Find tests to re-run
                test_records = driver.run_query(
                    "MATCH (r:Requirement {req_id: $rid})-[:VERIFIED_BY]->(tc:TestCase) RETURN tc.test_id as test_id",
                    {"rid": req_id}
                )
                
                affected_reqs.append({
                    "req_id": req_id,
                    "description": req['description'],
                    "section": sec['title'] if sec else "Unknown",
                    "confidence": round(final_conf, 3),
                    "link_method": rr['method'],
                    "tests_to_rerun": [tr['test_id'] for tr in test_records]
                })
                seen_reqs.add(req_id)

    report = {
        "changed_function": fn_id,
        "directly_affected_functions": direct,
        "transitively_affected_functions": transitive,
        "affected_requirements": affected_reqs
    }
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"impact_report_{timestamp}.json"
    filepath = os.path.join(config.OUTPUT_DIR, filename)
    
    with open(filepath, 'w') as f:
        json.dump(report, f, indent=2)
    
    return report
