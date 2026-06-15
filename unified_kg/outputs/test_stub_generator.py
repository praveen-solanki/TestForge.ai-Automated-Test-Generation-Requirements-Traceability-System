import os
import requests
from neo4j_driver import driver
import config

def run():
    query = """
    MATCH (fn:Function)-[impl:IMPLEMENTS {method: "identity"}]->(r:Requirement)
    WHERE NOT (r)-[:VERIFIED_BY]->(:TestCase)
    RETURN fn, r, impl
    """
    records = driver.run_query(query)
    
    os.makedirs(os.path.join(config.OUTPUT_DIR, "test_stubs"), exist_ok=True)
    
    for rec in records:
        fn = rec['fn']
        req = rec['r']
        
        prompt = f"""System: You are a Senior QA Engineer. Generate a pytest test stub for the following.
Return ONLY a Python code block. No explanation, no markdown fences.

Requirement: {req['req_id']} — {req['description']}
Function under test: {fn['signature']}
Docstring: {fn['docstring']}
LLM summary: {fn['llm_summary']}

Generate a pytest function with:
- A descriptive test name
- A docstring explaining what is being tested
- Arrange/Act/Assert comments
- Parameterized inputs if applicable
- The assert statement must test the requirement, not just call the function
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
            code = response.json()['choices'][0]['message']['content'].strip()
            if code.startswith("```python"): code = code[9:-3].strip()
            elif code.startswith("```"): code = code[3:-3].strip()
            
            stub_path = os.path.join(config.OUTPUT_DIR, "test_stubs", f"test_{req['req_id']}.py")
            with open(stub_path, 'w') as f:
                f.write(code)
            
            # Create TestCase Node
            test_id = f"test:{req['req_id']}"
            driver.upsert_node("TestCase", {"id": test_id}, {
                "test_id": test_id,
                "source": "spec",
                "status": "NOT_RUN"
            })
            driver.upsert_edge(req['id'], test_id, "VERIFIED_BY", {"coverage": 1.0})
            
        except Exception as e:
            print(f"Error generating test stub for {req['req_id']}: {e}")
