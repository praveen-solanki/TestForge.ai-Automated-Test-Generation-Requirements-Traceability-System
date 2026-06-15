import json
import os
import re
from hashlib import md5

# Import centralized configuration
try:
    from config import STAGE_05_JSON, STAGE_1_GRAPH
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import STAGE_05_JSON, STAGE_1_GRAPH

def generate_id(content):
    return md5(content.encode()).hexdigest()

def clean_text(text):
    """Normalize text for better matching."""
    if not text: return ""
    return re.sub(r'\s+', '', text).lower()

def process_kg_ingestion(input_path, output_path):
    if not os.path.exists(input_path):
        print(f"Error: Input file {input_path} not found.")
        return

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    doc_meta = data.get("doc_metadata", {})
    chunks_data = data.get("chunks", [])
    pages_data = data.get("pages", [])
    
    # 1. Build a lookup map from Page Elements to their ymin
    element_lookup = {}
    for page in pages_data:
        p_num = page.get("page")
        element_lookup[p_num] = []
        for el in page.get("result", []):
            txt = el.get("text", "")
            bbox = el.get("bbox", {})
            ymin = bbox.get("ymin", 0) if bbox else 0
            element_lookup[p_num].append((clean_text(txt[:100]), ymin))

    nodes = {}
    edges = []

    doc_name = data.get("doc_name", "Unknown_Doc")
    doc_node_id = f"doc_{generate_id(doc_name)}"
    nodes[doc_node_id] = {
        "id": doc_node_id,
        "label": "Document",
        "properties": {
            "name": doc_name,
            "version": doc_meta.get("version"),
            "status": "In Progress"
        }
    }

    sections = {}
    subsections = {}
    processed_chunks = []

    for chunk in chunks_data:
        metadata = chunk.get("metadata", {})
        p_num = metadata.get("page")
        body = chunk.get("body", "")
        
        ymin = metadata.get("bbox", {}).get("ymin") if metadata.get("bbox") else None
        
        if ymin is None:
            cleaned_body_start = clean_text(body[:100])
            for el_txt, el_ymin in element_lookup.get(p_num, []):
                if el_txt and el_txt in cleaned_body_start:
                    ymin = el_ymin
                    break
            if ymin is None: ymin = 0 

        unique_str = f"{body}_{p_num}_{ymin}"
        chunk_id = f"chunk_{generate_id(unique_str)}"
        
        processed_chunks.append({
            "id": chunk_id,
            "type": chunk.get("chunk_type"),
            "body": body,
            "embed_text": chunk.get("embed_text"),
            "page": p_num,
            "ymin": ymin,
            "section_title": metadata.get("section_title"),
            "subsection_title": metadata.get("subsection_title"),
            "cadence_completeness": metadata.get("cadence_completeness")
        })

    processed_chunks.sort(key=lambda x: (x['page'], x['ymin']))

    section_order_counter = 0
    for i, c in enumerate(processed_chunks):
        nodes[c['id']] = {
            "id": c['id'],
            "label": "Chunk",
            "properties": {
                "chunk_id": c['id'],
                "type": c['type'],
                "body": c['body'],
                "embed_text": c['embed_text'],
                "page": c['page'],
                "ymin": c['ymin'],
                "cadence_completeness": c['cadence_completeness']
            }
        }

        s_title = c['section_title']
        ss_title = c['subsection_title']
        current_parent_id = doc_node_id
        target_section_id = None

        if s_title:
            if s_title not in sections:
                section_order_counter += 1
                s_id = f"sec_{generate_id(s_title)}"
                sections[s_title] = s_id
                nodes[s_id] = {
                    "id": s_id,
                    "label": "Section",
                    "properties": {"title": s_title, "order": section_order_counter}
                }
                edges.append({"from": doc_node_id, "to": s_id, "type": "CONTAINS_SECTION"})
            target_section_id = sections[s_title]
            current_parent_id = target_section_id

        if ss_title:
            ss_key = (ss_title, c['page'])
            if ss_key not in subsections:
                ss_id = f"subsec_{generate_id(ss_title + str(c['page']))}"
                subsections[ss_key] = ss_id
                nodes[ss_id] = {
                    "id": ss_id,
                    "label": "Subsection",
                    "properties": {"title": ss_title, "page": c['page']}
                }
                if target_section_id:
                    edges.append({"from": target_section_id, "to": ss_id, "type": "HAS_SUBSECTION"})
                else:
                    edges.append({"from": doc_node_id, "to": ss_id, "type": "HAS_SUBSECTION"})
            current_parent_id = subsections[ss_key]
            edges.append({"from": current_parent_id, "to": c['id'], "type": "CONTAINS_CHUNK"})
        else:
            if target_section_id:
                edges.append({"from": target_section_id, "to": c['id'], "type": "CONTAINS_CHUNK"})
            else:
                edges.append({"from": doc_node_id, "to": c['id'], "type": "CONTAINS_CHUNK"})

        if i > 0:
            prev_c = processed_chunks[i-1]
            cross_page = (c['page'] != prev_c['page'])
            edges.append({"from": prev_c['id'], "to": c['id'], "type": "NEXT", "properties": {"cross_page": cross_page}})

        if c['type'] in ["Table"]:
            edges.append({"from": c['id'], "to": current_parent_id, "type": "TABULATES"})
        elif c['type'] in ["List-Block", "List Block"]:
            edges.append({"from": c['id'], "to": current_parent_id, "type": "ENUMERATES"})

    ss_by_title = {}
    for (title, page), ss_id in subsections.items():
        if title not in ss_by_title: ss_by_title[title] = []
        ss_by_title[title].append({"id": ss_id, "page": page})
    
    for title, instances in ss_by_title.items():
        if len(instances) > 1:
            instances.sort(key=lambda x: x['page'])
            for j in range(len(instances) - 1):
                edges.append({"from": instances[j]['id'], "to": instances[j+1]['id'], "type": "SAME_CONTEXT"})

    output_graph = {
        "metadata": {"source_document": doc_name, "total_nodes": len(nodes), "total_edges": len(edges)},
        "nodes": list(nodes.values()),
        "edges": edges
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_graph, f, indent=2)
    print(f"Graph Ingestion Complete. Output saved to {output_path}")

if __name__ == "__main__":
    input_file = os.path.join(os.getcwd(), STAGE_05_JSON)
    output_file = os.path.join(os.getcwd(), STAGE_1_GRAPH)
    process_kg_ingestion(input_file, output_file)
