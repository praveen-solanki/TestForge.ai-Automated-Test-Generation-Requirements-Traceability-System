import json
import datetime
import os
from neo4j_driver import driver
import config

def run():
    query = """
    MATCH (fn:Function)-[impl:IMPLEMENTS]->(r:Requirement)
    WHERE impl.drift_flagged = true
    RETURN fn.name as fn_name, fn.file as fn_file, r.req_id as req_id, 
           r.description as description, impl.confidence as confidence,
           impl.drift_delta as drift_delta, r.baseline_embedding IS NOT NULL as has_baseline
    ORDER BY impl.drift_delta DESC
    """
    results = driver.run_query(query)
    
    report = {
        "generated_at": datetime.datetime.now().isoformat(),
        "drift_incidents": [dict(r) for r in results]
    }
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"drift_report_{timestamp}.json"
    filepath = os.path.join(config.OUTPUT_DIR, filename)
    
    with open(filepath, 'w') as f:
        json.dump(report, f, indent=2)
    
    return report
