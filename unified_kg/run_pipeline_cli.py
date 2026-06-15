import os
import argparse
import config
from track1 import stage0_ingest, stage0b_merge, stage1_structural, stage2_extract, stage3_canonicalize, stage4_enrich, stage5_gap_bridge
from track2 import stage_a_ast, stage_b_callgraph, stage_c_summaries
from bridge import stage_bridge
from outputs import ghost_node_report, drift_report

def run_pipeline(repo_path, pdf_path=None, start_stage=0):
    print(f"Starting pipeline... Repo: {repo_path}, Start Stage: {start_stage}")
    
    stages = [
        # Track 2 (Code)
        ("parse_ast", lambda: stage_a_ast.run(repo_path)),
        ("build_callgraph", lambda: stage_b_callgraph.run()),
        ("gen_summaries", lambda: stage_c_summaries.run()),
        
        # Track 1 (Spec) - Only if pdf_path is provided
        ("ingest_pdf", lambda: stage0_ingest.run(pdf_path) if pdf_path else None),
        ("merge_chunks", lambda: stage0b_merge.run()),
        ("create_structural", lambda: stage1_structural.run(config.STAGE0B_CHUNKS, os.path.basename(pdf_path) if pdf_path else "unknown.pdf", "1.0")),
        ("extract_data", lambda: stage2_extract.run()),
        ("canonicalize", lambda: stage3_canonicalize.run()),
        ("enrich_relations", lambda: stage4_enrich.run()),
        ("bridge_gaps", lambda: stage5_gap_bridge.run()),
        
        # Cross-Track
        ("bridge_code_spec", lambda: stage_bridge.run()),
        
        # Reports
        ("ghost_report", lambda: ghost_node_report.run()),
        ("drift_report", lambda: drift_report.run())
    ]
    
    # Filter stages based on start_stage
    # If start_stage is a number, slice. If it's a name, find index.
    start_idx = 0
    if isinstance(start_stage, str):
        for i, (name, _) in enumerate(stages):
            if name == start_stage:
                start_idx = i
                break
    else:
        start_idx = int(start_stage)

    active_stages = stages[start_idx:]
    
    for i, (name, func) in enumerate(active_stages):
        current_step = start_idx + i
        print(f"\n>>> Stage {current_step}: {name}")
        try:
            func()
        except Exception as e:
            print(f"\nCRITICAL ERROR in Stage {name}: {e}")
            print(f"To resume, run with: --start-stage {name}")
            return False
            
    print("\nPipeline Complete!")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Unified KG Pipeline CLI")
    parser.add_argument("repo", help="Path to the repository")
    parser.add_argument("pdf", nargs="?", help="Path to the HLD/Spec PDF", default=None)
    parser.add_argument("--start-stage", help="Stage name or index to start from", default=0)
    
    args = parser.parse_args()
    
    run_pipeline(args.repo, args.pdf, args.start_stage)
