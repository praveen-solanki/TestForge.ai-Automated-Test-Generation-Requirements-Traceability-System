import json
import datetime
import os
from neo4j_driver import driver
import config

def run():
    query = """
    MATCH (r:Requirement)
    WHERE NOT (:Function)-[:IMPLEMENTS]->(r)
    OPTIONAL MATCH (r)<-[:EXTRACTED_FROM]-(c:Chunk)<-[:CONTAINS_CHUNK]-(s:Section)
    RETURN r.req_id as req_id, r.description as description, r.priority as priority, 
           r.source as source, s.title as chunk_source
    ORDER BY r.priority DESC, r.req_id ASC
    """
    results = driver.run_query(query)
    
    total_reqs = driver.run_query("MATCH (r:Requirement) RETURN count(r) as c")[0]['c']
    
    report = {
        "generated_at": datetime.datetime.now().isoformat(),
        "total_requirements": total_reqs,
        "unimplemented_count": len(results),
        "unimplemented_fraction": len(results) / total_reqs if total_reqs > 0 else 0,
        "ghost_nodes": [dict(r) for r in results]
    }
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ghost_nodes_{timestamp}.json"
    filepath = os.path.join(config.OUTPUT_DIR, filename)
    
    with open(filepath, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\nGhost Node Report generated: {filepath}")
    print(f"Total Requirements: {total_reqs}")
    print(f"Unimplemented: {len(results)}")
    
    return report
