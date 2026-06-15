import streamlit as st
import os
import time
from pathlib import Path
import config

# Track 1
from track1 import stage0_ingest, stage0b_merge, stage1_structural, stage2_extract, stage3_canonicalize, stage4_enrich, stage5_gap_bridge
# Track 2
from track2 import stage_a_ast, stage_b_callgraph, stage_c_summaries
# Bridge
from bridge import stage_bridge
# Outputs
from outputs import ghost_node_report, impact_report, drift_report, test_stub_generator
# Driver
from neo4j_driver import driver

st.set_page_config(page_title="Unified Code-Spec-Test KG", layout="wide")

st.title("Unified Code-Spec-Test Knowledge Graph")

# Sidebar
st.sidebar.header("Configuration")
pdf_file = st.sidebar.file_uploader("Upload HLD/Spec PDF", type=["pdf"])
repo_path = st.sidebar.text_input("Repository Path", value=os.getcwd())

run_track1 = st.sidebar.checkbox("Run Track 1 (Document)", value=True)
run_track2 = st.sidebar.checkbox("Run Track 2 (Code)", value=True)
run_bridge = st.sidebar.checkbox("Run Bridge", value=True)

if st.sidebar.button("Run Pipeline"):
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    steps = []
    if run_track2:
        steps.extend([
            ("Parsing AST", lambda: stage_a_ast.run(repo_path)),
            ("Building Callgraph", lambda: stage_b_callgraph.run()),
            ("Generating Function Summaries", lambda: stage_c_summaries.run())
        ])
    
    if run_track1:
        if pdf_file:
            # Save PDF temporarily
            temp_pdf = os.path.join(config.OUTPUT_DIR, "temp.pdf")
            with open(temp_pdf, "wb") as f:
                f.write(pdf_file.getbuffer())
            
            steps.extend([
                ("Ingesting PDF", lambda: stage0_ingest.run(temp_pdf)),
                ("Merging Chunks", lambda: stage0b_merge.run()),
                ("Creating Structural Graph", lambda: stage1_structural.run(config.STAGE0B_CHUNKS, pdf_file.name, "1.0")),
                ("Extracting Requirements & Entities", lambda: stage2_extract.run()),
                ("Canonicalizing Entities", lambda: stage3_canonicalize.run()),
                ("Enriching Relationships", lambda: stage4_enrich.run()),
                ("Bridging Semantic Gaps", lambda: stage5_gap_bridge.run())
            ])
        else:
            st.error("Please upload a PDF for Track 1")
    
    if run_bridge and run_track1 and run_track2:
        steps.append(("Running Bridge Stage", lambda: stage_bridge.run()))

    # Auto-reports
    steps.extend([
        ("Generating Ghost Node Report", lambda: ghost_node_report.run()),
        ("Generating Drift Report", lambda: drift_report.run())
    ])

    total_steps = len(steps)
    for i, (label, func) in enumerate(steps):
        status_text.text(f"Step {i+1}/{total_steps}: {label}...")
        try:
            func()
            progress_bar.progress((i + 1) / total_steps)
        except Exception as e:
            st.error(f"Pipeline failed at step '{label}': {e}")
            st.stop()
    
    status_text.text("Pipeline Complete!")
    st.success("Knowledge Graph Updated.")

# Metrics
st.header("Summary Metrics")
try:
    cols = st.columns(3)
    
    req_total = driver.run_query("MATCH (r:Requirement) RETURN count(r) as c")[0]['c']
    req_grounded = driver.run_query("MATCH (r:Requirement {grounded: true}) RETURN count(r) as c")[0]['c']
    req_ghost = driver.run_query("MATCH (r:Requirement) WHERE NOT (:Function)-[:IMPLEMENTS]->(r) RETURN count(r) as c")[0]['c']
    
    cols[0].metric("Total Requirements", req_total)
    cols[0].metric("Grounded Requirements", req_grounded)
    cols[0].metric("Ghost Requirements", req_ghost, delta_color="inverse")
    
    fn_total = driver.run_query("MATCH (f:Function) RETURN count(f) as c")[0]['c']
    call_total = driver.run_query("MATCH ()-[r:CALLS]->() RETURN count(r) as c")[0]['c']
    
    cols[1].metric("Total Functions", fn_total)
    cols[1].metric("Total CALLS Edges", call_total)
    
    impl_identity = driver.run_query("MATCH ()-[r:IMPLEMENTS {method: 'identity'}]->() RETURN count(r) as c")[0]['c']
    impl_similarity = driver.run_query("MATCH ()-[r:IMPLEMENTS {method: 'similarity'}]->() RETURN count(r) as c")[0]['c']
    
    cols[2].metric("Identity IMPLEMENTS", impl_identity)
    cols[2].metric("Similarity IMPLEMENTS", impl_similarity)
    
except Exception as e:
    st.info("Run the pipeline to populate metrics.")

# Tools
st.header("Analysis Tools")
with st.expander("Spec-Aware Impact Analysis"):
    fn_id = st.text_input("Enter Function ID (fn:path::name)")
    if st.button("Analyze Impact"):
        if fn_id:
            report = impact_report.run(fn_id)
            st.json(report)
        else:
            st.warning("Please enter a function ID")

col_btn = st.columns(2)
if col_btn[0].button("Generate Test Stubs"):
    test_stub_generator.run()
    st.success("Test stubs generated in outputs/test_stubs/")

# Report Downloads (simplified - real implementation would find latest file)
st.sidebar.header("Reports")
# Placeholder for download logic
