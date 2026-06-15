import json
import os
import hashlib
import config

def merge_chunks(raw_blocks_path):
    with open(raw_blocks_path, 'r') as f:
        blocks = json.load(f)
    
    chunks = []
    current_section = "None"
    section_stack = []
    
    current_body = ""
    current_vlm_summaries = []
    current_page = None
    
    # Simple heading detection
    def is_heading(block):
        return block['type'] == 'heading' or (block['type'] == 'text' and len(block['text']) < 100 and block['text'].strip().endswith(':'))

    for block in blocks:
        if is_heading(block):
            # Flush current chunk if any
            if current_body:
                chunks.append({
                    "body": current_body.strip(),
                    "vlm_summary": " ".join(current_vlm_summaries),
                    "page": current_page,
                    "breadcrumb": " > ".join(section_stack) if section_stack else "Introduction"
                })
                current_body = ""
                current_vlm_summaries = []

            txt = block['text'].strip()
            # Update section stack (naive implementation)
            if txt:
                section_stack = [txt] # In a real scenario, we'd handle hierarchy better
                current_section = txt

        else:
            if current_page is None: current_page = block['page']
            
            if len(current_body) + len(block['text']) > config.CHUNK_MAX_CHARS:
                # Flush
                chunks.append({
                    "body": current_body.strip(),
                    "vlm_summary": " ".join(current_vlm_summaries),
                    "page": current_page,
                    "breadcrumb": " > ".join(section_stack) if section_stack else "Introduction"
                })
                current_body = block['text']
                current_vlm_summaries = [block.get('vlm_summary', "")] if block.get('vlm_summary') else []
                current_page = block['page']
            else:
                current_body += "\n" + block['text']
                if block.get('vlm_summary'):
                    current_vlm_summaries.append(block['vlm_summary'])
                if current_page is None: current_page = block['page']

    # Final flush
    if current_body:
        chunks.append({
            "body": current_body.strip(),
            "vlm_summary": " ".join(current_vlm_summaries),
            "page": current_page,
            "breadcrumb": " > ".join(section_stack) if section_stack else "Introduction"
        })

    # Deduplicate
    seen_bodies = set()
    final_chunks = []
    for c in chunks:
        body_hash = hashlib.md5(c['body'].encode()).hexdigest()
        if body_hash not in seen_bodies:
            final_chunks.append(c)
            seen_bodies.add(body_hash)

    with open(config.STAGE0B_CHUNKS, 'w') as f:
        json.dump(final_chunks, f, indent=2)
    
    return final_chunks

def run():
    return merge_chunks(config.STAGE0_RAW)
