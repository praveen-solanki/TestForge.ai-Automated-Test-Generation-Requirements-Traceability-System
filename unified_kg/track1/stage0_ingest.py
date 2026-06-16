import requests
import json
import os
import config
import pdfplumber
from concurrent.futures import ThreadPoolExecutor

def process_page(page_num, text):
    """Worker function to structure a single page's text using vLLM."""
    if not text:
        return []
        
    prompt = f"""System: You are a document parser. Convert the following raw OCR text into a JSON array of blocks.
For each block, identify if it is a 'heading', 'text', 'table', or 'figure'. 
Focus on identifying section headings accurately.
Return ONLY a JSON array: [{{"type": "type", "text": "content", "page": {page_num}, "vlm_summary": "summary"}}]

Text:
{text}
"""
    try:
        response = requests.post(
            config.VLLM_URL,
            json={
                "model": config.VLLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0
            },
            timeout=120,
            proxies={"http": None, "https": None}
        )
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content'].strip()
        if content.startswith("```json"): content = content[7:-3].strip()
        elif content.startswith("```"): content = content[3:-3].strip()
        
        blocks = json.loads(content)
        # Ensure vlm_summary exists in each block
        for b in blocks:
            if 'vlm_summary' not in b:
                b['vlm_summary'] = ""
        return blocks
    except Exception as ve:
        print(f"vLLM structuring failed for page {page_num}: {ve}. Using raw block.")
        return [{"type": "text", "text": text, "page": page_num, "vlm_summary": ""}]

def ingest_pdf(pdf_path):
    """
    Ingest PDF using pdfplumber and parallel vLLM structuring.
    Removed NIM dependency as per requirement.
    """
    blocks = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"pdfplumber opened. Processing {len(pdf.pages)} pages in parallel...")
            
            # Prepare page data
            page_tasks = []
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                page_tasks.append((page_num, text))

            # Run parallel inference (adjust max_workers based on vLLM capacity)
            with ThreadPoolExecutor(max_workers=16) as executor:
                results = list(executor.map(lambda p: process_page(*p), page_tasks))
            
            for page_blocks in results:
                blocks.extend(page_blocks)
                    
        if not blocks:
            raise ValueError("No blocks extracted from PDF.")
            
        print(f"Ingestion complete. Extracted {len(blocks)} blocks.")
        return save_and_return(blocks)
    except Exception as e:
        error_msg = f"CRITICAL ERROR: Ingestion failed. Details: {e}"
        print(error_msg)
        raise RuntimeError(error_msg)

def save_and_return(blocks):
    os.makedirs(os.path.dirname(config.STAGE0_RAW), exist_ok=True)
    with open(config.STAGE0_RAW, 'w') as f:
        json.dump(blocks, f, indent=2)
    return blocks

def run(pdf_path):
    return ingest_pdf(pdf_path)

def save_and_return(blocks):
    os.makedirs(os.path.dirname(config.STAGE0_RAW), exist_ok=True)
    with open(config.STAGE0_RAW, 'w') as f:
        json.dump(blocks, f, indent=2)
    return blocks

def run(pdf_path):
    return ingest_pdf(pdf_path)
