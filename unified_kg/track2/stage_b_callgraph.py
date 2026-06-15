import re
from neo4j_driver import driver
import config

def build_callgraph():
    functions = driver.run_query("MATCH (fn:Function) RETURN fn.id as id, fn.name as name, fn.body as body")
    
    fn_names = {f['name'] for f in functions}
    fn_map = {f['name']: f['id'] for f in functions}

    for f in functions:
        body = f['body']
        if not body: continue
        
        # Simple pattern matching for calls
        # Matches function_name(
        potential_calls = re.findall(r'([a-zA-Z_][a-zA-Z0-9_]*)\(', body)
        
        for call_name in potential_calls:
            if call_name in fn_names and call_name != f['name']:
                driver.upsert_edge(f['id'], fn_map[call_name], "CALLS", {
                    "weight": 1.0,
                    "call_type": "direct"
                })

def run():
    build_callgraph()
