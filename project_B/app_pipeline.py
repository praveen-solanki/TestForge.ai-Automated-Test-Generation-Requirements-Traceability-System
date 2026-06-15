import streamlit as st
import os
import sys
import json
import subprocess
import time
from pathlib import Path
from dotenv import load_dotenv

# Import centralized configuration
try:
    from config import (OUTPUT_BASE_DIR, UPLOAD_DIR, DEFAULT_MERGE_SIZE, 
                        get_run_paths, DEFAULT_LLM_MODEL, ENTITY_RESOLUTION_MODEL)
except ImportError:
    # Fallback if running from a different context
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from config import (OUTPUT_BASE_DIR, UPLOAD_DIR, DEFAULT_MERGE_SIZE, 
                        get_run_paths, DEFAULT_LLM_MODEL, ENTITY_RESOLUTION_MODEL)

# Load environment variables
load_dotenv()

st.set_page_config(page_title="KG Test Pipeline (Benchmark Mode)", page_icon="🕸️", layout="wide")

# Custom CSS for theme-aware modern look
st.markdown("""
    <style>
    /* Use theme variables for text and background */
    .main-header {
        font-size: 2.5rem;
        color: var(--text-color);
        font-weight: 700;
        margin-bottom: 1rem;
    }
    .model-tag {
        background-color: rgba(13, 71, 161, 0.1);
        color: #42a5f5;
        padding: 0.2rem 0.6rem;
        border-radius: 0.4rem;
        font-size: 0.9rem;
        font-weight: 600;
        border: 1px solid rgba(66, 165, 245, 0.3);
    }
    /* Section containers */
    .stStatus {
        border-radius: 0.5rem;
    }
    /* Better code block visibility */
    pre {
        background-color: var(--secondary-background-color) !important;
        color: var(--text-color) !important;
        border: 1px solid rgba(128, 128, 128, 0.2);
    }
    </style>
    """, unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("⚙️ Benchmark Config")
    uploaded_file = st.file_uploader("Upload PDF Document", type="pdf")
    
    # Model Selection
    st.subheader("LLM Selection")
    selected_model = st.selectbox(
        "Primary Model (Extraction & Synthesis)",
        ["Qwen/Qwen2.5-72B-Instruct-AWQ", "qwen2.5:7b", "llama3:8b", "qwen2.5:32b"],
        index=0,
        help="This model will be used for all LLM-heavy stages (2, 5, 7)."
    )
    
    selected_er_model = st.selectbox(
        "Entity Resolution Model",
        ["Qwen/Qwen2.5-72B-Instruct-AWQ", "qwen2.5:32b", "qwen2.5:7b"],
        index=0,
        help="High-reasoning model recommended for Stage 3."
    )
    
    api_key = st.text_input("NVIDIA API Key", value=os.environ.get("NVIDIA_API_KEY", ""), type="password")
    
    st.divider()
    st.info("Benchmark Mode: Running with a specific model creates a unique run folder for easy comparison.")

# Main UI
st.markdown('<h1 class="main-header">Knowledge Graph Testing Pipeline <span class="model-tag">Benchmark Mode</span></h1>', unsafe_allow_html=True)

if not uploaded_file:
    st.warning("Please upload a PDF file to begin.")
else:
    if 'run_id' not in st.session_state:
        st.session_state.run_id = time.strftime("%Y%m%d-%H%M%S")
    
    doc_name = Path(uploaded_file.name).stem
    # Include Model Name in the Run directory for side-by-side comparison
    clean_model_name = selected_model.replace(":", "_").replace(".", "-")
    doc_run_name = f"{doc_name}_{clean_model_name}_{st.session_state.run_id}"
    
    # Get standard paths from config
    paths = get_run_paths(doc_run_name)
    
    # Save uploaded file
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    pdf_path = os.path.join(UPLOAD_DIR, f"{doc_run_name}.pdf")
    with open(pdf_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    st.write(f"📂 Run Directory: `Outputs/{doc_run_name}`")

    if st.button("🚀 Start Pipeline Execution"):
        stages = [
            ("Stage 0: PDF Analysis (Nemotron)", "nemotron_parse_client_vlm_enriched_stage_0"),
            ("Stage 0.5: Chunk Merging", "merge_stage_0_chunks"),
            ("Stage 1: Graph Ingestion", "kg_ingestion_logic_stage_1"),
            ("Stage 2: LLM Extraction", "kg_llm_extraction_stage_2"),
            ("Stage 3: Entity Resolution", "kg_entity_resolution_stage_3"),
            ("Stage 4: Graph Construction", "kg_graph_construction_stage_4"),
            ("Stage 5: Graph Reasoning", "kg_graph_reasoning_stage_5"),
            ("Stage 6: Path Enumeration", "kg_test_path_enumeration_stage_6"),
            ("Stage 7: Test Case Synthesis", "kg_test_case_synthesis_stage_7")
        ]

        progress_bar = st.progress(0)
        
        for i, (stage_name, module_name) in enumerate(stages):
            st.markdown(f"### {stage_name}")
            with st.status(f"Executing {stage_name}...", expanded=True) as status:
                log_placeholder = st.empty()
                
                try:
                    env = os.environ.copy()
                    env["NVIDIA_API_KEY"] = api_key
                    env["PYTHONPATH"] = os.path.dirname(os.path.abspath(__file__))
                    
                    if module_name == "nemotron_parse_client_vlm_enriched_stage_0":
                        cmd = [
                            sys.executable, 
                            os.path.join(env["PYTHONPATH"], f"{module_name}.py"),
                            "--pdf", pdf_path,
                            "--output_dir", OUTPUT_BASE_DIR
                        ]
                    elif module_name == "merge_stage_0_chunks":
                        cmd = [
                            sys.executable,
                            os.path.join(env["PYTHONPATH"], f"{module_name}.py"),
                            "--input", paths["stage_0_json"],
                            "--output_json", paths["stage_05_json"],
                            "--output_md", paths["stage_05_viz"],
                            "--size", str(DEFAULT_MERGE_SIZE)
                        ]
                    else:
                        # Construct script code with MODEL_NAME overrides
                        if module_name == "kg_ingestion_logic_stage_1":
                            script_code = f"import {module_name}; {module_name}.process_kg_ingestion(r'{paths['stage_05_json']}', r'{paths['stage_1_graph']}')"
                        elif module_name == "kg_llm_extraction_stage_2":
                            script_code = f"import {module_name}; {module_name}.MODEL_NAME='{selected_model}'; {module_name}.INPUT_GRAPH=r'{paths['stage_1_graph']}'; {module_name}.OUTPUT_FILE=r'{paths['stage_2_extractions']}'; {module_name}.main()"
                        elif module_name == "kg_entity_resolution_stage_3":
                            script_code = f"import {module_name}; {module_name}.MODEL_NAME='{selected_er_model}'; {module_name}.INPUT_EXTRACTIONS=r'{paths['stage_2_extractions']}'; {module_name}.INPUT_GRAPH=r'{paths['stage_1_graph']}'; {module_name}.OUTPUT_CANONICAL=r'{paths['stage_3_canonical']}'; {module_name}.OUTPUT_RESOLVED=r'{paths['stage_3_resolved']}'; {module_name}.main()"
                        elif module_name == "kg_graph_construction_stage_4":
                            script_code = f"import {module_name}; {module_name}.INPUT_GRAPH=r'{paths['stage_1_graph']}'; {module_name}.INPUT_CANONICAL=r'{paths['stage_3_canonical']}'; {module_name}.INPUT_RESOLVED=r'{paths['stage_3_resolved']}'; {module_name}.OUTPUT_ENRICHED=r'{paths['stage_4_enriched']}'; {module_name}.OUTPUT_REPORT=r'{paths['stage_4_report']}'; {module_name}.main()"
                        elif module_name == "kg_graph_reasoning_stage_5":
                            script_code = f"import {module_name}; {module_name}.MODEL_NAME='{selected_model}'; {module_name}.INPUT_GRAPH=r'{paths['stage_4_enriched']}'; {module_name}.OUTPUT_GRAPH=r'{paths['stage_4_enriched']}'; {module_name}.OUTPUT_REPORT=r'{paths['stage_5_report']}'; {module_name}.main()"
                        elif module_name == "kg_test_path_enumeration_stage_6":
                            script_code = f"import {module_name}; {module_name}.INPUT_GRAPH=r'{paths['stage_4_enriched']}'; {module_name}.OUTPUT_PATHS=r'{paths['stage_6_paths']}'; {module_name}.OUTPUT_REPORT=r'{paths['stage_6_report']}'; {module_name}.main()"
                        elif module_name == "kg_test_case_synthesis_stage_7":
                            script_code = f"import {module_name}; {module_name}.MODEL_NAME='{selected_model}'; {module_name}.INPUT_PATHS=r'{paths['stage_6_paths']}'; {module_name}.OUTPUT_TEST_CASES=r'{paths['stage_7_cases']}'; {module_name}.OUTPUT_REPORT=r'{paths['stage_7_report']}'; {module_name}.main()"
                        
                        cmd = [sys.executable, "-c", script_code]

                    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
                    logs = []
                    for line in process.stdout:
                        logs.append(line)
                        log_placeholder.code("".join(logs[-15:]))
                    process.wait()
                    if process.returncode != 0: raise Exception(f"Process failed with code {process.returncode}")
                    
                    status.update(label=f"✅ {stage_name} Complete", state="complete", expanded=False)
                    progress_bar.progress((i + 1) / len(stages))
                    
                    if i == 0:
                        st.success(f"Extracted content to {paths['run_dir']}")
                    elif i == 2:
                        with open(paths['stage_1_graph']) as f:
                            data = json.load(f)
                            c1, c2 = st.columns(2)
                            c1.metric("Nodes", len(data.get('nodes', [])))
                            c2.metric("Edges", len(data.get('edges', [])))
                    elif i == 7:
                        with open(paths['stage_6_paths']) as f:
                            data = json.load(f)
                            st.metric("Test Paths Generated", len(data))
                    elif i == 8:
                        with open(paths['stage_7_cases']) as f:
                            data = json.load(f)
                            st.success(f"Generated {len(data)} Test Cases with {selected_model}")
                            st.dataframe(data)
                            
                except Exception as e:
                    status.update(label=f"❌ {stage_name} Failed", state="error")
                    st.error(f"Error in {stage_name}: {str(e)}")
                    st.stop()

        st.balloons()
        st.success(f"Pipeline Execution with {selected_model} Completed!")

    # --- Side-by-Side Comparison Viewer ---
    if os.path.exists(OUTPUT_BASE_DIR):
        st.divider()
        st.markdown("### 📊 Model Comparison Viewer")
        
        all_runs = sorted([d for d in os.listdir(OUTPUT_BASE_DIR) if os.path.isdir(os.path.join(OUTPUT_BASE_DIR, d))], reverse=True)
        
        if len(all_runs) >= 1:
            st.info("Select two different runs (models) to compare their outputs side-by-side.")
            c1, c2 = st.columns(2)
            with c1:
                run_a = st.selectbox("Run A (e.g. Model 1):", all_runs, index=0, key="run_a")
            with c2:
                # Default to index 1 if it exists
                default_idx = 1 if len(all_runs) > 1 else 0
                run_b = st.selectbox("Run B (e.g. Model 2):", all_runs, index=default_idx, key="run_b")

            # Selection of file type to compare
            file_to_compare = st.radio("File to Compare:", 
                                     ["stage_7_test_cases.json", "stage_3_canonical_entities.json", "stage_0_merged_chunks_viz.md"], 
                                     horizontal=True)

            col_a, col_b = st.columns(2)
            
            for col, run, label in [(col_a, run_a, "RUN A"), (col_b, run_b, "RUN B")]:
                with col:
                    st.subheader(label)
                    st.caption(f"Folder: `{run}`")
                    fpath = os.path.join(OUTPUT_BASE_DIR, run, file_to_compare)
                    if os.path.exists(fpath):
                        try:
                            with open(fpath, "r", encoding="utf-8") as f:
                                if fpath.endswith(".json"):
                                    data = json.load(f)
                                    if file_to_compare == "stage_7_test_cases.json":
                                        # Show as high-level list for quick scan
                                        st.write(f"Total Test Cases: **{len(data)}**")
                                        for tc in data[:10]: # Preview first 10
                                            with st.expander(f"{tc.get('TC ID')}: {tc.get('Test Scenario')}"):
                                                st.json(tc)
                                    else:
                                        st.json(data)
                                else:
                                    st.markdown(f.read())
                        except Exception as e:
                            st.error(f"Error reading file: {e}")
                    else:
                        st.warning(f"File `{file_to_compare}` not found in this run.")
        else:
            st.info("Run the pipeline at least once to see comparison options.")
