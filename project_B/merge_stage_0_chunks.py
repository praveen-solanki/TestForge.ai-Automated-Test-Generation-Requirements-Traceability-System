import json
import os
import argparse
import re
from hashlib import md5

# Import centralized configuration
try:
    from config import DEFAULT_MERGE_SIZE
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import DEFAULT_MERGE_SIZE

def generate_id(content):
    return md5(content.encode()).hexdigest()

def strip_stage_0_preamble(body, section, subsection):
    """
    Strips the 'Section / Subsection' preamble added by Stage 0.
    """
    if not body:
        return body
        
    # Construct potential preambles
    patterns = []
    if section and subsection:
        patterns.append(f"{section} / {subsection}\n")
        patterns.append(f"{section} / {subsection}")
    elif section:
        patterns.append(f"{section}\n")
        patterns.append(f"{section} / \n")
        patterns.append(f"{section} / ")
        patterns.append(section)

    cleaned_body = body
    for p in patterns:
        if cleaned_body.startswith(p):
            cleaned_body = cleaned_body[len(p):].lstrip()
            break
            
    return cleaned_body

def generate_markdown_report(merged_chunks, output_path):
    lines = ["# Merged Chunking Visualization Report (Deduplicated Headers)\n"]
    for i, c in enumerate(merged_chunks):
        lines.append(f"## CHUNK {i+1} | {c.get('chunk_type', 'Unknown')}")
        lines.append(f"- **Page:** {c['metadata'].get('page')}")
        lines.append(f"- **Section:** {c['metadata'].get('section_title')}")
        lines.append(f"- **Subsections Included:** {c['metadata'].get('all_subsections') or c['metadata'].get('subsection_title') or 'N/A'}")
        lines.append(f"- **Size:** {len(c['body'])} characters\n")
        lines.append("```text")
        lines.append(c["body"])
        lines.append("```")
        lines.append("\n---\n")
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))
    print(f"Markdown report saved to: {output_path}")

def merge_chunks_by_section(input_path, output_json_path, output_md_path, max_size=None):
    """
    Merges chunks and deduplicates Stage 0 preambles.
    """
    if max_size is None:
        max_size = DEFAULT_MERGE_SIZE

    if not os.path.exists(input_path):
        print(f"Error: Input file {input_path} not found.")
        return

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    original_chunks = data.get("chunks", [])
    if not original_chunks:
        print("No chunks found in input file.")
        return

    merged_chunks = []
    
    # Initialize first group
    first_chunk = original_chunks[0].copy()
    sec = first_chunk["metadata"].get("section_title")
    sub = first_chunk["metadata"].get("subsection_title")
    
    cleaned_body = strip_stage_0_preamble(first_chunk["body"], sec, sub)
    
    if sub:
        first_chunk["body"] = f"[Subsection: {sub}]\n{cleaned_body}"
    else:
        first_chunk["body"] = cleaned_body
        
    current_group = first_chunk
    current_group["metadata"]["all_subsections"] = [sub] if sub else []
    
    for i in range(1, len(original_chunks)):
        next_chunk = original_chunks[i].copy()
        
        curr_section = current_group["metadata"].get("section_title")
        next_section = next_chunk["metadata"].get("section_title")
        next_sub = next_chunk["metadata"].get("subsection_title")
        
        cleaned_next_body = strip_stage_0_preamble(next_chunk["body"], next_section, next_sub)
        
        if next_sub and next_sub not in current_group["metadata"]["all_subsections"]:
            tagged_body = f"\n\n[Subsection: {next_sub}]\n{cleaned_next_body}"
        else:
            tagged_body = f"\n\n{cleaned_next_body}"
            
        combined_len = len(current_group["body"]) + len(tagged_body)
        
        if curr_section == next_section and combined_len <= max_size:
            current_group["body"] += tagged_body
            if next_sub and next_sub not in current_group["metadata"]["all_subsections"]:
                current_group["metadata"]["all_subsections"].append(next_sub)
            
            comp1 = current_group["metadata"].get("cadence_completeness", 1.0)
            comp2 = next_chunk["metadata"].get("cadence_completeness", 1.0)
            current_group["metadata"]["cadence_completeness"] = round((comp1 + comp2) / 2, 2)
        else:
            subs_str = ", ".join([str(s) for s in current_group["metadata"]["all_subsections"]])
            current_group["embed_text"] = f"Section: {current_group['metadata'].get('section_title')} | Subsections: {subs_str} | Body: {current_group['body'][:150]}..."
            if current_group["metadata"]["all_subsections"]:
                current_group["metadata"]["subsection_title"] = current_group["metadata"]["all_subsections"][0]
            
            merged_chunks.append(current_group)
            
            if next_sub:
                next_chunk["body"] = f"[Subsection: {next_sub}]\n{cleaned_next_body}"
            else:
                next_chunk["body"] = cleaned_next_body
                
            current_group = next_chunk
            current_group["metadata"]["all_subsections"] = [next_sub] if next_sub else []

    subs_str = ", ".join([str(s) for s in current_group["metadata"]["all_subsections"]])
    current_group["embed_text"] = f"Section: {current_group['metadata'].get('section_title')} | Subsections: {subs_str} | Body: {current_group['body'][:150]}..."
    if current_group["metadata"]["all_subsections"]:
        current_group["metadata"]["subsection_title"] = current_group["metadata"]["all_subsections"][0]
    merged_chunks.append(current_group)

    output_data = data.copy()
    output_data["chunks"] = merged_chunks
    output_data["processing_notes"] = {
        "original_chunk_count": len(original_chunks),
        "merged_chunk_count": len(merged_chunks),
        "merge_strategy": f"Same Section, Max {max_size} chars, Deduplicated Breadcrumbs"
    }

    with open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2)

    print(f"Merge Complete! Original: {len(original_chunks)}, Merged: {len(merged_chunks)}")
    
    generate_markdown_report(merged_chunks, output_md_path)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Merge Stage 0 chunks and deduplicate headers.")
    parser.add_argument("--input", required=True, help="Path to stage_0_markdown_bbox.json")
    parser.add_argument("--output_json", required=True, help="Path to save the merged JSON")
    parser.add_argument("--output_md", required=True, help="Path to save the merged MD")
    parser.add_argument("--size", type=int, default=DEFAULT_MERGE_SIZE, help="Max character limit")

    args = parser.parse_args()
    merge_chunks_by_section(args.input, args.output_json, args.output_md, args.size)
