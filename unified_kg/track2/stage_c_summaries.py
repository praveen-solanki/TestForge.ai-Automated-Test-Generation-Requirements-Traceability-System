import requests
from neo4j_driver import driver
import config

def get_llm_summary(fn_data):
    prompt = f"""System: You are a software architect. In exactly one sentence, describe what domain
concept or business requirement this function implements. Be specific to the domain,
not the implementation. Do not describe the code mechanics.

User: Function name: {fn_data['name']}
Signature: {fn_data['signature']}
Docstring: {fn_data['docstring']}
Body: {fn_data['body']}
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
        response.raise_for_status()
        summary = response.json()['choices'][0]['message']['content'].strip()
        return summary
    except Exception as e:
        print(f"Error getting summary for {fn_data['name']}: {e}")
        return ""

def run():
    functions = driver.run_query("MATCH (fn:Function) WHERE fn.llm_summary IS NULL OR fn.llm_summary = '' RETURN fn")
    
    for record in functions:
        fn = record['fn']
        summary = get_llm_summary(fn)
        if not summary and not fn.get('body'):
            # Fallback for abstract/stub
            summary = fn['name'].replace('_', ' ').capitalize()
        
        if summary:
            driver.upsert_node("Function", {"id": fn['id']}, {"llm_summary": summary})
