import json
import hashlib
from neo4j_driver import driver
import config

def run(chunks_path, doc_name, doc_version):
    with open(chunks_path, 'r') as f:
        chunks = json.load(f)
    
    doc_id = f"doc:{doc_name}"
    doc_hash = hashlib.sha256(json.dumps(chunks).encode()).hexdigest()
    
    # Create Document Node
    driver.upsert_node("Document", {"id": doc_id}, {
        "name": doc_name,
        "version": doc_version,
        "hash": doc_hash
    })

    # Track sections to avoid duplicates
    sections = {}

    for i, chunk in enumerate(chunks):
        breadcrumb = chunk['breadcrumb']
        parts = breadcrumb.split(" > ")
        
        parent_id = doc_id
        for depth, part in enumerate(parts):
            sec_id = f"sec:{doc_name}:{part}" # Simplified ID
            if sec_id not in sections:
                driver.upsert_node("Section", {"id": sec_id}, {
                    "title": part,
                    "order": depth + 1,
                    "level": depth + 1,
                    "doc_name": doc_name
                })
                if depth == 0:
                    driver.upsert_edge(doc_id, sec_id, "CONTAINS_SECTION")
                    driver.upsert_edge(sec_id, doc_id, "PART_OF")
                else:
                    prev_part = parts[depth-1]
                    prev_sec_id = f"sec:{doc_name}:{prev_part}"
                    driver.upsert_edge(prev_sec_id, sec_id, "HAS_SUBSECTION", {"order": depth + 1})
                sections[sec_id] = True
            parent_id = sec_id

        # Create Chunk Node
        chunk_id = f"chunk:{doc_name}:{chunk['page']}:{i}"
        driver.upsert_node("Chunk", {"id": chunk_id}, {
            "body": chunk['body'],
            "page": chunk['page'],
            "vlm_summary": chunk.get('vlm_summary', ''),
            "breadcrumb": breadcrumb
        })
        driver.upsert_edge(parent_id, chunk_id, "CONTAINS_CHUNK")
