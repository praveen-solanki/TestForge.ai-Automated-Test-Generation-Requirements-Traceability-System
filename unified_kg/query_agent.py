import json
import requests
import re
from neo4j_driver import driver
import config

SCHEMA_PROMPT = """
You are a Neo4j Cypher expert. Your ONLY job is to translate a user's natural language question into a valid Cypher query based on the exact schema provided below.
DO NOT answer the question from your own knowledge. DO NOT provide explanations.
Return ONLY the raw Cypher query. Do not wrap it in markdown blockticks like ```cypher. 

# EXACT NEO4J SCHEMA
Nodes and Properties (EVERY node has a project_id property):
- Document: id, name, version, hash, project_id
- Section: id, title, order, level, doc_name, project_id
- Chunk: id, body, page, vlm_summary, breadcrumb, project_id
- Requirement: id, req_id, description, priority, source, grounded, baseline_embedding, project_id
- Entity: id, name, category, aliases, code_grounded, project_id
- File: id, path, hash, last_modified, project_id
- Function: id, name, signature, docstring, lineage_id, file, line_start, line_end, body, previous_names, llm_summary, baseline_embedding, project_id
- TestCase: id, test_id, source, status, project_id

Edges (Relationships) and Properties (EVERY edge has a project_id property):
- (Document)-[:CONTAINS_SECTION]->(Section)
- (Section)-[:PART_OF]->(Document)
- (Section)-[:HAS_SUBSECTION {order}]->(Section)
- (Section)-[:CONTAINS_CHUNK]->(Chunk)
- (Requirement)-[:EXTRACTED_FROM {confidence, method, project_id}]->(Chunk)
- (Chunk)-[:MENTIONS {confidence, project_id}]->(Entity)
- (Function)-[:DEFINED_IN]->(File)
- (Function)-[:CALLS {weight, call_type, project_id}]->(Function)
- (Function)-[:IMPLEMENTS {similarity, method, confidence, created_at, keyword_boosted, drift_flagged, drift_delta, project_id}]->(Requirement)
- (Entity)-[:SEMANTIC_INFERENCE {confidence, method, project_id}]->(Entity)
- (Entity)-[:ENFORCES | :DEPENDS_ON | :TRIGGERS {confidence, method, project_id}]->(Entity)
- (Requirement)-[:VERIFIED_BY {coverage, project_id}]->(TestCase)

IMPORTANT CYPHER RULES:
- ALWAYS filter by project_id using the parameter $pid on EVERY node and edge in your MATCH patterns.
- Example: MATCH (f:Function {project_id: $pid})-[r:IMPLEMENTS {project_id: $pid}]->(req:Requirement {project_id: $pid})
- Use `LIMIT` if the user asks for "some", "a few", or "top".
- Make searches case-insensitive if appropriate (e.g., `WHERE toLower(fn.name) CONTAINS 'auth'`).
- For graph traversal (impact), use variable length paths, e.g., `MATCH (f1:Function {project_id: $pid})-[:CALLS*1..3 {project_id: $pid}]->(f2:Function {project_id: $pid})`.
- Always return specific, readable properties rather than whole node objects if possible (e.g., `RETURN r.req_id, r.description`).
"""

def vllm_request(system_prompt, user_content):
    try:
        response = requests.post(
            config.VLLM_URL,
            json={
                "model": config.VLLM_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                "temperature": 0
            },
            timeout=30
        )
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content'].strip()
        return content
    except Exception as e:
        return f"ERROR: LLM request failed: {e}"

def generate_cypher(question, history):
    history_text = "\n".join([f"User: {q}\nSystem: {a}" for q, a in history])
    user_content = f"Conversation History:\n{history_text}\n\nUser Question: {question}\n\nRaw Cypher Query:"
    
    raw_cypher = vllm_request(SCHEMA_PROMPT, user_content)
    
    if raw_cypher.startswith("ERROR"):
        return None, raw_cypher
        
    # Strip markdown if the LLM ignores instructions
    cypher = raw_cypher
    if cypher.startswith("```"):
        # Match ```cypher ... ``` or just ``` ... ```
        match = re.search(r"```(?:\w+)?\n?(.*?)\n?```", cypher, re.DOTALL)
        if match:
            cypher = match.group(1).strip()
    return cypher, None

def format_answer(question, results, history):
    system_prompt = """You are a helpful software architecture assistant.
You will be provided with raw data returned from a Neo4j database graph query.
Answer the user's question concisely in plain English based ONLY on the provided data.
Do not invent or assume any information outside the provided data.
If the data is empty, state that no matching information was found in the graph."""

    history_text = "\n".join([f"User: {q}\nSystem: {a}" for q, a in history])
    
    # Truncate results if they are too massive to avoid context overflow
    results_str = str(results)
    if len(results_str) > 10000:
        results_str = results_str[:10000] + "\n... [TRUNCATED DUE TO SIZE]"
        
    user_content = f"History:\n{history_text}\n\nQuestion: {question}\n\nGraph Data: {results_str}\n\nAnswer:"
    return vllm_request(system_prompt, user_content)

def run_chat_loop():
    history = []
    
    while True:
        try:
            question = input("\nQ: ").strip()
            if not question:
                continue
            if question.lower() in ['exit', 'quit']:
                break
            if question.lower() == 'clear':
                history = []
                print("Context cleared.")
                continue
            
            print("Translating to Cypher...")
            cypher, err = generate_cypher(question, history)
            
            if err:
                print(err)
                continue
                
            if not cypher:
                print("Failed to generate a valid Cypher query.")
                continue
                
            print(f"Executing Cypher:\n\033[90m{cypher}\033[0m")
            
            try:
                # In shell mode, we use project_id "default" or whatever is set
                results = driver.run_query(cypher, {"pid": driver.project_id})
            except Exception as e:
                print(f"Neo4j Error: {e}")
                continue
                
            print("Formatting answer...")
            answer = format_answer(question, results, history)
            print(f"\nA: {answer}")
            
            history.append((question, answer))
            if len(history) > 3:
                history.pop(0)
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"\nUnexpected error: {e}")
            
    print("\nExiting Query Agent.")

if __name__ == "__main__":
    print("UKG Query Agent \u2014 ask anything about your codebase.")
    print("Type 'exit' to quit, 'clear' to reset context.\n")
    run_chat_loop()
