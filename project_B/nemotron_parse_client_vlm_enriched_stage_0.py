"""
Nemotron Parse Pipeline — PDF → JSON + MD (VLM Enriched)
=========================================================
Converts one PDF or an entire folder of PDFs into structured outputs
using NVIDIA's Nemotron Parse NIM API.
Additionally, enriches Picture, Image, Figure, and Table elements
by cropping their regions and sending them to an Ollama VLM (qwen3-vl:8b-instruct).

Workflow:
1. RAW EXTRACTION: Call NIM API for all pages (Parallel).
2. STRICT NOISE FILTERING: Strip Headers, Footers, TOC and extract metadata.
3. VLM ENRICHMENT: Crop and describe images/tables using Ollama (Parallel).
4. COORDINATE SORTING: Unified sorting for logical reading order.
5. CHUNKING & OUTPUT: ECC State Machine and MD/JSON generation.

.env file (place in the same directory as this script):
  NVIDIA_API_KEY=nvapi-xxxxxxxxxxxxxxxxxxxx

Requirements:
  pip install requests pdf2image Pillow python-dotenv
  apt-get install poppler-utils
"""

import os
import sys
import base64
import json
import mimetypes
import requests
import argparse
import time
import tempfile
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    from PIL import Image
except ImportError:
    pass

# Import centralized configuration
try:
    from config import NVAI_URL, NEMOTRON_TOOLS
except ImportError:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import NVAI_URL, NEMOTRON_TOOLS

# ─── Load API key from .env ───────────────────────────────────────────────────
def load_api_key() -> str:
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, _, value = line.partition("=")
                    key   = key.strip()
                    value = value.strip().strip('"').strip("'")
                    os.environ[key] = value
    api_key = os.environ.get("NVIDIA_API_KEY", "")
    if not api_key:
        print("\n[ERROR] NVIDIA_API_KEY not found.")
        sys.exit(1)
    return api_key


# ─── NVIDIA NIM API config ────────────────────────────────────────────────────
TOOLS = NEMOTRON_TOOLS


# ─── Utility functions ────────────────────────────────────────────────────────
def _read_image_as_base64(path: str):
    with open(path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode("ascii")
    mime, _ = mimetypes.guess_type(path)
    if mime is None:
        mime = "image/jpeg"
    return b64, mime

def _generate_content(tool_name: str, b64_str: str, mime: str):
    media_tag = f'<img src="data:{mime};base64,{b64_str}" />'
    content   = f"{media_tag}"
    tool_spec = [{"type": "function", "function": {"name": tool_name}}]
    return content, tool_spec


# ─── Call Nemotron Parse API ──────────────────────────────────────────────────
def call_nemotron_parse(image_path: str, tool_name: str, api_key: str,
                        max_retries: int = 3) -> dict:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    b64_str, mime   = _read_image_as_base64(image_path)
    content, tool_spec = _generate_content(tool_name, b64_str, mime)
    inputs = {
        "model": "nvidia/nemotron-parse",
        "messages": [{"role": "user", "content": content}],
        "tools": tool_spec,
        "tool_choice": {"type": "function", "function": {"name": tool_name}},
        "max_tokens": 8192,
    }
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(NVAI_URL, headers=headers, json=inputs, timeout=180)
            response.raise_for_status()
            return response.json()
        except Exception:
            if attempt == max_retries: raise
            time.sleep(3 * attempt)

def extract_result(api_response: dict):
    try:
        choices = api_response.get("choices", [])
        if not choices: return None
        message = choices[0].get("message", {})
        tool_calls = message.get("tool_calls", [])
        if tool_calls:
            args_str = tool_calls[0].get("function", {}).get("arguments", "[]")
            parsed = json.loads(args_str)
            if isinstance(parsed, list) and len(parsed) > 0 and isinstance(parsed[0], list):
                parsed = parsed[0]
            return parsed
        return None
    except Exception:
        return None


# ─── Coordinate Sorting Logic ─────────────────────────────────────────────────
def coordinate_sort(blocks: list) -> list:
    if not blocks: return []
    valid = [b for b in blocks if isinstance(b, dict) and "bbox" in b]
    invalid = [b for b in blocks if not (isinstance(b, dict) and "bbox" in b)]
    def get_sort_key(b):
        bbox = b.get("bbox", {})
        # Sort by top-to-bottom (ymin) first, then left-to-right (xmin)
        return (bbox.get("ymin", 0), bbox.get("xmin", 0), bbox.get("ymax", 0), bbox.get("xmax", 0))
    return invalid + sorted(valid, key=get_sort_key)


# ─── Pre-Processing Logic ─────────────────────────────────────────────────────
def preprocess_all_pages(all_page_results: list, doc_stem: str):
    doc_metadata = {
        "doc_name": doc_stem,
        "total_pages": len(all_page_results),
        "version": None, "copyright": None, "internal_id": None, "date": None
    }
    page_metadata_map = {}
    section_map = {}
    allowed_types = {
        "Title", "Section-header", "Text", "List-item", 
        "Table", "Picture", "Caption", "Formula", 
        "Footnote", "Bibliography"
    }
    
    # Enhanced Regex for Bosch HLD Headers/Footers
    re_version = re.compile(r"Version\s+(\d+)", re.IGNORECASE)
    re_copyright = re.compile(r"©\s+.*", re.IGNORECASE)
    re_date = re.compile(r"(\d{2}/\d{2}/\d{4})")
    re_doc_id = re.compile(r"([\w\d\\._-]+\.docx?)", re.IGNORECASE)
    re_toc_line = re.compile(r"^(.*?)\.{2,}\s*(\d+)$")
    
    # Header/Footer content patterns to skip even if labeled as Text
    noise_patterns = [
        re.compile(r"Quality System Template", re.IGNORECASE),
        re.compile(r"Object Orientated Design - HLD", re.IGNORECASE),
        re.compile(r"QST-SWE-20", re.IGNORECASE),
        re.compile(r"Page\s+\d+\s+of\s+\d+", re.IGNORECASE),
        re.compile(r"This is the exclusive property of BGSW/BGSV", re.IGNORECASE),
        re.compile(r"uncontrolled copy", re.IGNORECASE),
        re.compile(r"TABLE OF CONTENTS", re.IGNORECASE)
    ]

    for page_data in all_page_results:
        page_num = page_data["page"]
        original_result = page_data["result"]
        if not isinstance(original_result, list): continue
        filtered_result = []
        page_metadata_map[page_num] = {"page": page_num, "header_text": None}
        for element in original_result:
            el_type = element.get("type", "")
            el_text = element.get("text", "").strip()
            
            # Fix Problem 5: Clean LaTeX Math Artifacts early
            replacements = {
                r"\\\(\s*bullet\s*\\\)": "•",
                r"\\\(\s*rightarrow\s*\\\)": "→",
                r"\\\(\s*times\s*\\\)": "×",
                r"\\\(\s*le\s*\\\)": "≤",
                r"\\\(\s*ge\s*\\\)": "≥"
            }
            for pattern, replacement in replacements.items():
                el_text = re.sub(pattern, replacement, el_text, flags=re.IGNORECASE)
            element["text"] = el_text

            bbox = element.get("bbox", {})
            ymin = bbox.get("ymin", 0)
            ymax = bbox.get("ymax", 0)

            # Fix Problem 1: Improved TOC noise filtering (detect hidden TOC lines)
            if re_toc_line.search(el_text):
                # Always skip TOC lines regardless of how they are labeled
                for line in el_text.split("\n"):
                    match = re_toc_line.search(line.strip())
                    if match:
                        section_name = match.group(1).strip("* ").strip()
                        try: section_map[section_name] = int(match.group(2))
                        except ValueError: pass
                continue

            # Heuristic override: if it matches noise patterns, treat as Header/Footer
            if any(p.search(el_text) for p in noise_patterns):
                if ymin < 0.1: el_type = "Page-header"
                else: el_type = "Page-footer"

            if el_type == "Caption" and ymin > 0.9 and re_copyright.search(el_text):
                el_type = "Page-footer"

            # Map synonyms to canonical 'Picture' class
            if el_type in ("Figure", "Image"):
                el_type = "Picture"
                element["type"] = "Picture"

            if el_type in ("Page-header", "Header"):
                page_metadata_map[page_num]["header_text"] = el_text
                if not doc_metadata["version"]:
                    v_match = re_version.search(el_text)
                    if v_match: doc_metadata["version"] = v_match.group(1)
                continue
            elif el_type in ("Page-footer", "Footer"):
                if not doc_metadata["copyright"]:
                    c_match = re_copyright.search(el_text)
                    if c_match: doc_metadata["copyright"] = c_match.group(0).split(".")[0].strip()
                if not doc_metadata["date"]:
                    d_match = re_date.search(el_text)
                    if d_match: doc_metadata["date"] = d_match.group(1)
                if not doc_metadata["internal_id"]:
                    id_match = re_doc_id.search(el_text)
                    if id_match: doc_metadata["internal_id"] = id_match.group(1)
                continue
            elif el_type in ("Table-of-contents", "TOC"):
                for line in el_text.split("\n"):
                    match = re_toc_line.search(line.strip())
                    if match:
                        section_name = match.group(1).strip("* ").strip()
                        try: section_map[section_name] = int(match.group(2))
                        except ValueError: pass
                continue
            elif el_type in allowed_types:
                filtered_result.append(element)
        page_data["result"] = filtered_result
    return doc_metadata, page_metadata_map, section_map


# ─── VLM Enrichment Logic ─────────────────────────────────────────────────────
def enrich_with_vlm(result_list: list, page_image_path: str, page_idx: int) -> list:
    target_types = {"Picture", "Image", "Figure", "Table"}
    img = None
    new_result_list = []
    skip_next_if_caption = False

    for i, element in enumerate(result_list):
        el_type = element.get("type", "")
        el_text = element.get("text", "")

        # If this is a caption for a skipped image, skip it
        if el_type == "Caption" and skip_next_if_caption:
            skip_next_if_caption = False
            continue
        skip_next_if_caption = False

        if el_type in target_types and "bbox" in element:
            bbox = element["bbox"]
            ymin, ymax = bbox.get("ymin", 0), bbox.get("ymax", 0)

            print(f"      [VLM] Enriching page {page_idx}, type {el_type} ...", end=" ", flush=True)
            try:
                if img is None: img = Image.open(page_image_path)
                img_w, img_h = img.size
                is_normalized = bbox.get("xmax", 0) <= 1.1 and bbox.get("ymax", 0) <= 1.1
                if is_normalized:
                    left, top = bbox.get("xmin", 0) * img_w, bbox.get("ymin", 0) * img_h
                    right, bottom = bbox.get("xmax", 1) * img_w, bbox.get("ymax", 1) * img_h
                else:
                    left, top = bbox.get("xmin", 0), bbox.get("ymin", 0)
                    right, bottom = bbox.get("xmax", img_w), bbox.get("ymax", img_h)
                
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    crop_path = tmp.name
                img.crop((left, top, right, bottom)).save(crop_path)
                with open(crop_path, "rb") as f:
                    img_b64 = base64.b64encode(f.read()).decode("utf-8")
                os.remove(crop_path)

                # Strict VLM Prompt for raw data with SKIP instruction
                prompt = (
                    f"Analyze this {el_type} from a technical document.\n"
                    "1. If it is a Table: Extract ALL data into a raw Markdown table. DO NOT add preambles like 'Here is the table'.\n"
                    "2. If it is a Figure/Diagram: Describe the technical content, flow, or architecture in detail. "
                    "Focus strictly on information. NO conversational filler.\n"
                    "3. If this element appears to be a logo, watermark, decorative element, or contains no meaningful technical information, "
                    "output exactly: SKIP"
                )

                payload = {
                    "model": "qwen3-vl:8b-instruct",
                    "prompt": prompt,
                    "images": [img_b64], "stream": False
                }
                vlm_resp = requests.post("http://localhost:11434/api/generate", json=payload, timeout=220)
                vlm_resp.raise_for_status()
                vlm_text = vlm_resp.json().get("response", "").strip()

                if vlm_text and vlm_text.upper() != "SKIP":
                    element["text"] = vlm_text
                    new_result_list.append(element)
                    print("✓")
                else:
                    print("✗ (Skipped/Filtered)")
                    # Clean up orphaned captions
                    # Look-behind: Remove caption if it was just added before this image (common for tables)
                    if new_result_list and new_result_list[-1].get("type") == "Caption":
                        new_result_list.pop()
                    # Look-ahead: Flag to skip the next element if it's a caption (common for figures)
                    skip_next_if_caption = True

            except Exception as e:
                print(f"✗ ({e})")
                new_result_list.append(element)
        else:
            new_result_list.append(element)
    
    # In-place update to ensure all downstream logic uses the filtered list
    result_list[:] = new_result_list
    return result_list


def build_embed_text(body, doc_name, page, section, subsection, chunk_type):
    sub_part = f" [Subsection: {subsection}]" if subsection else ""
    prefix = (f"[Document: {doc_name}] [Page: {page}] "
              f"[Section: {section}]{sub_part} [Type: {chunk_type}]")
    return f"{prefix}\n\n{body}"

def get_cadence_type(state):
    has_table  = state.last_table_in_cadence
    has_figure = state.last_figure_in_cadence
    has_list   = state.last_list_in_cadence
    if has_table and has_figure: return "Full Exposition"
    if has_table:  return "Evidenced Concept"
    if has_figure: return "Illustrated Concept"
    if has_list:   return "List Block"
    return "Concept Declaration"

def merge_small_sections(chunks, min_tokens=150):
    SKIP = {"Table", "FigureBlock", "Formula", "navigation_stub",
            "List-Block", "Citation", "visual_stub"}
    out, i = [], 0
    while i < len(chunks):
        c = chunks[i]
        tok = int(len(c.get("body","").split()) * 1.3)
        if (c["chunk_type"] not in SKIP
                and tok < min_tokens
                and i + 1 < len(chunks)):
            nxt = chunks[i + 1]
            if (nxt["chunk_type"] not in SKIP
                    and nxt["metadata"].get("section_title") == c["metadata"].get("section_title")
                    and nxt["metadata"].get("subsection_title") == c["metadata"].get("subsection_title")):
                nxt["body"] = c["body"] + "\n\n" + nxt["body"]
                nxt["embed_text"] = build_embed_text(
                    nxt["body"],
                    nxt["metadata"].get("doc_name",""),
                    nxt["metadata"].get("page", 0),
                    nxt["metadata"].get("section_title",""),
                    nxt["metadata"].get("subsection_title",""),
                    nxt["chunk_type"]
                )
                i += 1
                continue
        out.append(c)
        i += 1
    return out


# ─── ECC Chunker ──────────────────────────────────────────────────────────────
class ChunkerState:
    def __init__(self):
        self.current_section = None
        self.current_subsection = None
        self.cadence_buffer = []
        self.list_buffer = []
        self.last_emitted_chunk = None
        self.prev_raw_type = None
        self.visual_stub_registry = []
        self.citations = []
        self.chunks = []
        self.cadence_start_page = None
        self.last_table_in_cadence  = False
        self.last_figure_in_cadence = False
        self.last_list_in_cadence   = False

    def get_token_count(self, text: str) -> int:
        return int(len(text.split()) * 1.3)

    def split_text_by_threshold(self, text: str, threshold: int = 800):
        tokens = self.get_token_count(text)
        if tokens <= threshold: return [text], 1.0
        sentences = re.split(r'(?<=[.!?])\s+', text)
        parts, current = [], ""
        for s in sentences:
            if self.get_token_count(current + s) < threshold: current += s + " "
            else:
                parts.append(current.strip())
                current = s + " "
        if current: parts.append(current.strip())
        return parts, 0.7

def latex_table_to_md(latex: str) -> str:
    if "\\begin{tabular}" not in latex: return latex
    rows = []
    content = re.search(r'\\begin\{tabular\}.*?\\end\{tabular\}', latex, re.DOTALL)
    if not content: return latex
    for line in content.group(0).split("\\\\"):
        if "&" in line:
            clean = re.sub(r'\\[\w]+(?:\{.*?\})?', '', line)
            cells = [c.strip() for c in clean.split("&")]
            rows.append("| " + " | ".join(cells) + " |")
    if not rows: return latex
    cell_count = rows[0].count("|") - 1
    if cell_count > 0:
        rows.insert(1, "|" + "|".join(["---"] * cell_count) + "|")
    return "\n".join(rows)

def run_ecc_chunker(all_page_results: list, doc_meta: dict):
    state = ChunkerState()
    element_stream = []
    for p in all_page_results:
        for el in p["result"]:
            el["page_num"] = p["page"]
            element_stream.append(el)

    idx = 0
    while idx < len(element_stream):
        el = element_stream[idx]
        el_type, el_text, p_num = el.get("type"), el.get("text", "").strip(), el["page_num"]

        def emit_cadence():
            if state.cadence_buffer:
                body = " ".join(state.cadence_buffer)
                parts, comp = state.split_text_by_threshold(body)
                cad_page = state.cadence_start_page or p_num
                cad_type = get_cadence_type(state)
                for part in parts:
                    chunk = {"chunk_type": cad_type, "body": part, "metadata": {
                        "section_title": state.current_section, "subsection_title": state.current_subsection,
                        "page": cad_page, "cadence_completeness": comp
                    }}
                    chunk["embed_text"] = build_embed_text(
                        chunk["body"], doc_meta["doc_name"], cad_page,
                        state.current_section or "", state.current_subsection or "", cad_type
                    )
                    state.chunks.append(chunk)
                    state.last_emitted_chunk = chunk
                state.cadence_buffer = []
                state.cadence_start_page = None
                state.last_table_in_cadence = False
                state.last_figure_in_cadence = False
                state.last_list_in_cadence = False

        def emit_list():
            if state.list_buffer:
                list_body = "\n".join([f"- {item}" for item in state.list_buffer])
                merged = False
                if state.last_emitted_chunk and state.last_emitted_chunk["chunk_type"] in ("Concept Declaration", "Text"): # Backward compat for "Text"
                    prev = state.last_emitted_chunk["body"]
                    intro_phrases = ["include", "following", "are", "consists of", "below"]
                    if (prev.endswith(":") or any(w in prev.lower()[-30:] for w in intro_phrases)) and state.get_token_count(prev + list_body) < 600:
                        state.last_emitted_chunk["body"] += "\n" + list_body
                        state.last_emitted_chunk["chunk_type"] = "List-Block"
                        # Re-build embed_text for merged list
                        state.last_emitted_chunk["embed_text"] = build_embed_text(
                            state.last_emitted_chunk["body"], doc_meta["doc_name"], 
                            state.last_emitted_chunk["metadata"]["page"],
                            state.current_section or "", state.current_subsection or "", "List-Block"
                        )
                        merged = True
                if not merged:
                    preamble = f"{state.current_section or ''} / {state.current_subsection or ''}\n" if state.current_section or state.current_subsection else ""
                    chunk = {"chunk_type": "List-Block", "body": preamble + list_body, "metadata": {
                        "section_title": state.current_section, "subsection_title": state.current_subsection,
                        "page": p_num, "cadence_completeness": 1.0
                    }}
                    chunk["embed_text"] = build_embed_text(
                        chunk["body"], doc_meta["doc_name"], p_num,
                        state.current_section or "", state.current_subsection or "", "List-Block"
                    )
                    state.chunks.append(chunk)
                    state.last_emitted_chunk = chunk
                state.list_buffer = []

        if el_type == "Title":
            if state.prev_raw_type == "Title" and not state.cadence_buffer:
                stub = {"chunk_type": "navigation_stub", "body": f"Section exists but has no content: {state.current_section}", 
                                   "metadata": {"section_title": state.current_section, "cadence_completeness": 0.2}}
                stub["embed_text"] = build_embed_text(stub["body"], doc_meta["doc_name"], p_num, state.current_section or "", "", "navigation_stub")
                state.chunks.append(stub)
            emit_cadence()
            # Fix Problem 3: Normalize titles (remove ##)
            state.current_section = re.sub(r'^#+\s*', '', el_text).strip()
            state.current_subsection = None
            state.prev_raw_type = "Title"

        elif el_type == "Section-header":
            # Fix Problem 11: Unconditional flush to prevent cross-module collapse
            emit_cadence()
            
            clean_title = re.sub(r'^#+\s*', '', el_text).strip()
            # Fix Problem 2: Promote numbered top-level sections to current_section
            if re.match(r'^\d+(\.0)?\s+', clean_title):
                state.current_section = clean_title
                state.current_subsection = None
            else:
                state.current_subsection = clean_title
            state.prev_raw_type = "Section-header"

        elif el_type == "Text":
            if state.last_emitted_chunk and state.last_emitted_chunk["chunk_type"] in ("Table", "FigureBlock") and state.get_token_count(el_text) < 150:
                state.last_emitted_chunk["metadata"]["post_element_text"] = el_text
            else: 
                if not state.cadence_start_page: state.cadence_start_page = p_num
                state.cadence_buffer.append(el_text)
            state.prev_raw_type = "Text"

        elif el_type == "List-item":
            state.list_buffer.append(el_text)
            state.last_list_in_cadence = True
            if idx + 1 >= len(element_stream) or element_stream[idx+1].get("type") != "List-item": 
                emit_list()
            state.prev_raw_type = "List-item"

        elif el_type == "Table":
            emit_cadence()
            table_md = latex_table_to_md(el_text)
            pre, has_cap = "", False
            if idx > 0 and element_stream[idx-1].get("type") == "Caption":
                pre, has_cap = element_stream[idx-1].get("text", "") + "\n", True
            elif idx + 1 < len(element_stream) and element_stream[idx+1].get("type") == "Caption":
                table_md += "\n" + element_stream[idx+1].get("text", "")
                has_cap, idx = True, idx + 1
            if not has_cap: pre = (f"{state.current_section} - {state.current_subsection}\n" if state.current_subsection else f"{state.current_section}\n")
            chunk = {"chunk_type": "Table", "body": pre + table_md, "metadata": {
                "section_title": state.current_section, "subsection_title": state.current_subsection,
                "page": p_num, "bbox": el.get("bbox"), "has_caption": has_cap, "cadence_completeness": 1.0
            }}
            chunk["embed_text"] = build_embed_text(chunk["body"], doc_meta["doc_name"], p_num, state.current_section or "", state.current_subsection or "", "Table")
            state.chunks.append(chunk); state.last_emitted_chunk = chunk
            state.prev_raw_type = "Table"

        elif el_type == "Picture":
            emit_cadence()
            if idx + 1 < len(element_stream) and element_stream[idx+1].get("type") == "Caption":
                chunk = {"chunk_type": "FigureBlock", "body": element_stream[idx+1].get("text", ""), "metadata": {
                    "section_title": state.current_section, "subsection_title": state.current_subsection,
                    "page": p_num, "bbox": el.get("bbox"), "image_path": f"page_{p_num:03d}.png", "cadence_completeness": 1.0
                }}
                chunk["embed_text"] = build_embed_text(chunk["body"], doc_meta["doc_name"], p_num, state.current_section or "", state.current_subsection or "", "FigureBlock")
                state.chunks.append(chunk); state.last_emitted_chunk = chunk; idx += 1
            else:
                stub = {
                    "chunk_type": "visual_stub",
                    "page": p_num,
                    "bbox": el.get("bbox"),
                    "image_path": f"page_{p_num:03d}.png",
                    "section_title": state.current_section,
                    "subsection_title": state.current_subsection,
                    "nearest_text_before": (state.last_emitted_chunk["body"][-150:] if state.last_emitted_chunk else ""),
                    "vlm_description": el_text if el_text else "",
                    "vlm_enriched": bool(el_text),
                    "cadence_completeness": 0.9 if el_text else 0.3
                }
                stub["body"] = f"Visual Element on page {p_num}. Description: {stub['vlm_description']}"
                stub["embed_text"] = build_embed_text(stub["body"], doc_meta["doc_name"], p_num, state.current_section or "", state.current_subsection or "", "visual_stub")
                state.visual_stub_registry.append(stub)
            state.prev_raw_type = "Picture"

        elif el_type == "Formula":
            emit_cadence()
            formula_body = (
                f"Mathematical formula in '{state.current_subsection or state.current_section}'."
                f"\n\nLaTeX: {el_text[:300]}"
            )
            if state.cadence_buffer:
                formula_body = state.cadence_buffer[-1][-150:] + "\n\n" + formula_body
            
            chunk = {"chunk_type": "Formula", "body": formula_body, "metadata": {
                "formula_latex": el_text, "section_title": state.current_section, "page": p_num, "bbox": el.get("bbox"), "cadence_completeness": 1.0
            }}
            chunk["embed_text"] = build_embed_text(chunk["body"], doc_meta["doc_name"], p_num, state.current_section or "", state.current_subsection or "", "Formula")
            state.chunks.append(chunk); state.last_emitted_chunk = chunk
            state.prev_raw_type = "Formula"

        elif el_type == "Footnote":
            if state.get_token_count(el_text) > 100:
                chunk = {"chunk_type": "Footnote", "body": el_text, "metadata": {"section_title": state.current_section, "page": p_num, "cadence_completeness": 1.0}}
                chunk["embed_text"] = build_embed_text(chunk["body"], doc_meta["doc_name"], p_num, state.current_section or "", "", "Footnote")
                state.chunks.append(chunk)
            elif state.last_emitted_chunk:
                if "footnotes" not in state.last_emitted_chunk["metadata"]: state.last_emitted_chunk["metadata"]["footnotes"] = []
                state.last_emitted_chunk["metadata"]["footnotes"].append(el_text)
            state.prev_raw_type = "Footnote"

        elif el_type == "Bibliography":
            cite = {
                "chunk_type": "Citation", "page": p_num, "body": el_text, 
                "metadata": {"raw_text": el_text}
            }
            cite["embed_text"] = build_embed_text(cite["body"], doc_meta["doc_name"], p_num, "Bibliography", "", "Citation")
            state.citations.append(cite)
            state.prev_raw_type = "Bibliography"

        idx += 1
    emit_cadence()
    return state.chunks, state.visual_stub_registry, state.citations


def chunks_to_markdown_viz(chunks):
    lines = ["# Chunking Visualization Report\n"]
    for i, c in enumerate(chunks):
        lines.append(f"## CHUNK {i+1} | {c['chunk_type']}")
        meta = c.get("metadata", {})
        sec = meta.get("section_title") or "N/A"
        sub = meta.get("subsection_title") or "N/A"
        page = meta.get("page") or "N/A"
        lines.append(f"- **Page:** {page}")
        lines.append(f"- **Section:** {sec}")
        lines.append(f"- **Subsection:** {sub}")
        lines.append("\n" + c['body'] + "\n")
        lines.append("---\n")
    return "\n".join(lines)


# ─── PDF Conversion ───────────────────────────────────────────────────────────
def pdf_to_images(pdf_path: str, output_dir: str, dpi: int = 150) -> list:
    from pdf2image import convert_from_path
    print(f"  [→] Converting PDF to images at {dpi} DPI ...")
    images = convert_from_path(pdf_path, dpi=dpi, fmt="png")
    paths = []
    for i, img in enumerate(images, start=1):
        p = os.path.join(output_dir, f"page_{i:03d}.png")
        img.save(p, "PNG"); paths.append(p)
    print(f"  [✓] {len(images)} page(s) converted\n")
    return paths


# ─── Results to Markdown ──────────────────────────────────────────────────────
def elements_to_markdown(elements: list) -> str:
    lines = []
    for el in elements:
        t, txt = el.get("type", ""), el.get("text", "")
        # Extra newlines for Title/Headers to prevent run-on sentences
        if t in ("Title", "Section-header"): lines.append(f"\n\n{txt}\n")
        elif t == "Table": lines.append(f"\n{latex_table_to_md(txt)}\n")
        elif t == "Picture": 
            if txt: lines.append(f"\n*[Figure detected]*\n{txt}\n")
        elif t == "Caption": lines.append(f"*{txt}*\n")
        elif t == "List-item": lines.append(f"- {txt}\n")
        elif t == "Footnote": lines.append(f"> {txt}\n")
        else: lines.append(f"{txt}\n")
    return "\n".join(lines)

def results_to_markdown(all_page_results: list, doc_name: str) -> str:
    lines = [f"# {doc_name}\n"]
    for page in all_page_results:
        lines.append(f"\n---\n\n## Page {page['page']}\n")
        if not page["result"]: lines.append("*[No content]*\n"); continue
        lines.append(elements_to_markdown(page["result"]))
    return "\n".join(lines)


# ─── Process one PDF file ─────────────────────────────────────────────────────
def process_pdf(pdf_path: Path, api_key: str, output_root: str, dpi: int, workers: int):
    doc_name = pdf_path.stem
    # Ensure output_root is a Path
    doc_output_dir = Path(output_root) / doc_name
    pages_dir = doc_output_dir / "pages"
    images_dir = doc_output_dir / "_page_images"
    raw_output_dir = doc_output_dir / "_raw_nemotron_output"

    pages_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)
    raw_output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*60}\n  Document : {pdf_path.name}\n  Output   : {doc_output_dir.resolve()}\n{'='*60}")
    image_paths = pdf_to_images(str(pdf_path), str(images_dir), dpi=dpi)
    total_pages = len(image_paths)

    for tool_name in TOOLS:
        print(f"\n  [MODE] {tool_name}\n  {'─'*38}")
        all_page_results = []
        
        print(f"  [1/5] Extracting raw elements (Parallel, workers={workers}) ...")
        def _extract_page(args):
            idx, img_path = args
            res = extract_result(call_nemotron_parse(img_path, tool_name, api_key))
            return {"page": idx, "image": os.path.basename(img_path), "image_path": img_path, "result": res}

        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_page = {executor.submit(_extract_page, (i, path)): i for i, path in enumerate(image_paths, 1)}
            for future in as_completed(future_to_page):
                page_data = future.result()
                all_page_results.append(page_data)
                print(f"    [✓] Page {page_data['page']} extracted")
        
        # Initial sort by page number
        all_page_results.sort(key=lambda x: x["page"])

        # Save RAW extraction results for auditing
        for p in all_page_results:
            raw_path = raw_output_dir / f"page_{p['page']:03d}_raw.json"
            raw_save = p.copy(); raw_save.pop("image_path", None)
            with open(raw_path, "w", encoding="utf-8") as f:
                json.dump(raw_save, f, ensure_ascii=False, indent=2)

        print(f"  [2/5] Running Pre-Processing & Strict Noise Filtering ...", end=" ", flush=True)
        doc_meta, page_metadata, sec_map = preprocess_all_pages(all_page_results, doc_name)
        print("✓")

        print(f"  [3/5] Enriching elements with VLM (Parallel, workers={workers}) ...")
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_vlm = {executor.submit(enrich_with_vlm, p["result"], p["image_path"], p["page"]): p["page"] 
                             for p in all_page_results if isinstance(p["result"], list)}
            for future in as_completed(future_to_vlm):
                p_num = future_to_vlm[future]
                future.result()

        # [CRITICAL] Unified Step: Sort page elements ONCE before all downstream tasks
        print(f"  [4/5] Applying Unified Coordinate Sorting ...", end=" ", flush=True)
        for p in all_page_results:
            if isinstance(p["result"], list):
                p["result"] = coordinate_sort(p["result"])
        print("✓")

        print(f"  [5/5] Running Advanced ECC Chunking State Machine ...", end=" ", flush=True)
        chunks, stubs, cites = run_ecc_chunker(all_page_results, doc_meta)
        chunks = merge_small_sections(chunks)
        print("✓")

        # Save Chunk Visualization
        viz_path = doc_output_dir / "stage_0_chunks_viz.md"
        with open(viz_path, "w", encoding="utf-8") as f:
            f.write(chunks_to_markdown_viz(chunks))
        print(f"      [✓] Saved visualization: {viz_path.name}")

        # Save Visual Stubs if any
        if stubs:
            stubs_path = doc_output_dir / "stage_0_visual_stubs.json"
            with open(stubs_path, "w", encoding="utf-8") as f:
                json.dump(stubs, f, ensure_ascii=False, indent=2)
            print(f"      [✓] Saved {len(stubs)} visual stubs: {stubs_path.name}")

        # Use the SAME sorted results for JSON, MD, and page-wise outputs
        for p in all_page_results:
            # Save sorted page-wise JSON
            json_path = pages_dir / f"page_{p['page']:03d}_{tool_name}.json"
            save = p.copy(); save.pop("image_path", None)
            with open(json_path, "w", encoding="utf-8") as f: json.dump(save, f, ensure_ascii=False, indent=2)
            
            # Save sorted page-wise MD
            md_path = pages_dir / f"page_{p['page']:03d}_{tool_name}.md"
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(f"## Page {p['page']}\n\n")
                if p["result"]: f.write(elements_to_markdown(p["result"]))
                else: f.write("*[No content]*\n")

        doc_json = {"doc_name": pdf_path.name, "tool_mode": tool_name, "total_pages": total_pages,
                    "doc_metadata": doc_meta, "page_metadata": page_metadata, "section_map": sec_map,
                    "chunks": chunks, "visual_stubs": stubs, "citations": cites, "pages": all_page_results}
        for p in doc_json["pages"]: p.pop("image_path", None)
        
        final_json_path = doc_output_dir / f"stage_0_{tool_name}.json"
        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(doc_json, f, ensure_ascii=False, indent=2)
        print(f"      [✓] Saved master JSON: {final_json_path.name}")
        
        final_md_path = doc_output_dir / f"stage_0_{tool_name}.md"
        with open(final_md_path, "w", encoding="utf-8") as f:
            f.write(results_to_markdown(all_page_results, doc_name))
        print(f"      [✓] Saved master MD: {final_md_path.name}")
        
    print(f"\n  [✓] Finished: {pdf_path.name}")


# ─── Collect PDFs ─────────────────────────────────────────────────────────────
def collect_pdfs(pdf_arg, pdf_dir_arg) -> list:
    pdfs = []
    if pdf_arg:
        p = Path(pdf_arg)
        if p.exists() and p.suffix.lower() == ".pdf": pdfs.append(p.resolve())
    if pdf_dir_arg:
        d = Path(pdf_dir_arg)
        if d.is_dir(): pdfs.extend([p.resolve() for p in sorted(d.glob("*.pdf"))])
    if not pdfs: print("[ERROR] No PDFs found."); sys.exit(1)
    return list(dict.fromkeys(pdfs))


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Nemotron Enriched Pipeline")
    parser.add_argument("--pdf", help="Path to a single PDF")
    parser.add_argument("--pdf_dir", help="Path to a folder of PDFs")
    parser.add_argument("--output_dir", default="output", help="Output root")
    parser.add_argument("--dpi", type=int, default=300, help="DPI")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers")
    args = parser.parse_args()
    if not args.pdf and not args.pdf_dir: sys.exit(1)
    
    api_key = load_api_key()
    pdfs = collect_pdfs(args.pdf, args.pdf_dir)
    for i, p in enumerate(pdfs, 1):
        print(f"\n[{i}/{len(pdfs)}] Starting: {p.name}")
        try: process_pdf(p, api_key, args.output_dir, args.dpi, args.workers)
        except Exception as e: print(f"  [ERROR] {e}")

# Apply configuration changes
import sys
try:
    from config import NVAI_URL as CFG_NVAI_URL, NEMOTRON_TOOLS as CFG_TOOLS
    NVAI_URL = CFG_NVAI_URL
    TOOLS = CFG_TOOLS
except ImportError:
    pass
