import os
import argparse
import json
import time
import shutil
import config
from neo4j_driver import driver
from track1 import stage0_ingest, stage0b_merge, stage1_structural, stage2_extract, stage3_canonicalize, stage4_enrich, stage5_gap_bridge
from track2 import stage_a_ast, stage_b_callgraph, stage_c_summaries
from bridge import stage_bridge
from outputs import ghost_node_report, drift_report, coverage_badge
from utils import github

def save_active_project_metadata(project_id, source, status="Running"):
    metadata_file = os.path.join(config.OUTPUT_DIR, "active_project.json")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    metadata = {
        "project_name": project_id,
        "source": source,
        "loaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": status
    }
    
    with open(metadata_file, "w") as f:
        json.dump(metadata, f, indent=2)

def update_status(project_id, stage_name, progress, error=None, last_completed=None):
    # Keep the legacy status file for backward compatibility if needed, 
    # but primarily update the active_project.json status.
    status_file = os.path.join(config.OUTPUT_DIR, "pipeline_status.json")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    current_status = {}
    if os.path.exists(status_file):
        try:
            with open(status_file, "r") as f:
                current_status = json.load(f)
        except:
            pass
            
    project_status = {
        "running": progress < 100 and error is None,
        "current_stage": stage_name,
        "progress": progress,
        "last_completed": last_completed or current_status.get(project_id, {}).get("last_completed", "Never"),
        "error": error
    }
    
    current_status[project_id] = project_status
    
    with open(status_file, "w") as f:
        json.dump(current_status, f, indent=2)
        
    # Also update the active_project summary status
    if error:
        save_active_project_metadata(project_id, "Unknown", status=f"Failed: {error}")

def run_pipeline(repo_path, pdf_path=None, start_stage=0, project_id="default", source="Local"):
    print(f"Starting pipeline for project '{project_id}'... Repo: {repo_path}")
    
    # 1. FULL GRAPH WIPE (MANDATORY)
    try:
        driver.clear_database()
        driver.set_project(project_id)
        driver.run_schema_init()
    except Exception as e:
        print(f"CRITICAL ERROR during database wipe: {e}")
        update_status(project_id, "Wipe", 0, error=str(e))
        return False

    # 2. METADATA TRACKING
    save_active_project_metadata(project_id, source, status="Running")
    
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
    
    start_idx = 0
    if isinstance(start_stage, str):
        for i, (name, _) in enumerate(stages):
            if name == start_stage:
                start_idx = i
                break
    else:
        start_idx = int(start_stage)

    active_stages = stages[start_idx:]
    total_stages = len(stages)
    
    for i, (name, func) in enumerate(active_stages):
        current_step = start_idx + i
        progress = int((current_step / total_stages) * 100)
        update_status(project_id, name, progress)
        
        print(f"\n>>> Stage {current_step}: {name}")
        try:
            func()
        except Exception as e:
            print(f"\nCRITICAL ERROR in Stage {name}: {e}")
            update_status(project_id, name, progress, error=str(e))
            return False
            
    print("\nPipeline Complete!")
    update_status(project_id, "Complete", 100, last_completed=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    save_active_project_metadata(project_id, source, status="Complete")
    
    print("\n>>> Generating Coverage Badge")
    coverage_badge.run()
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Unified KG Pipeline CLI")
    parser.add_argument("repo", nargs="?", help="Path to the repository", default=None)
    parser.add_argument("pdf", nargs="?", help="Path to the HLD/Spec PDF", default=None)
    parser.add_argument("--project", help="Project ID for isolation", default="default")
    parser.add_argument("--github-url", help="Public GitHub repository URL")
    parser.add_argument("--start-stage", help="Stage name or index to start from", default=0)
    parser.add_argument("--query", action="store_true", help="Launch the natural language query agent")
    parser.add_argument("--badge", action="store_true", help="Generate the coverage badge only")
    
    args = parser.parse_args()
    
    if args.badge:
        driver.set_project(args.project)
        from outputs import coverage_badge
        coverage_badge.run()
        import sys
        sys.exit(0)
        
    if args.query:
        driver.set_project(args.project)
        import query_agent
        query_agent.run_chat_loop()
        import sys
        sys.exit(0)
    
    # 3. CLONED REPO CLEANUP
    repos_base = os.path.join(config.BASE_DIR, "repos")
    if os.path.exists(repos_base):
        print(">>> Cleaning up previous cloned repos...")
        shutil.rmtree(repos_base)
    os.makedirs(repos_base, exist_ok=True)

    repo = args.repo
    source = "Local"
    if args.github_url:
        source = args.github_url
        print(f"Analyzing GitHub repo: {args.github_url}")
        target_dir = os.path.join(repos_base, args.project)
        
        if not github.validate_github_url(args.github_url):
            print(f"Invalid GitHub URL: {args.github_url}")
            update_status(args.project, "Validation", 0, error="Invalid GitHub URL")
            import sys
            sys.exit(1)
            
        update_status(args.project, "Cloning", 0)
        if not github.clone_repo(args.github_url, target_dir):
            update_status(args.project, "Cloning", 0, error="Clone failed")
            import sys
            sys.exit(1)
            
        # Limits validation
        py_files = github.count_python_files(target_dir)
        repo_size = github.get_repo_size_kb(target_dir)
        print(f"Repo info: {py_files} Python files, {repo_size} KB")
        
        if py_files > 500:
             update_status(args.project, "Validation", 0, error=f"Repo too complex ({py_files} py files). Limit is 500.")
             import sys
             sys.exit(1)
             
        if repo_size > 102400: # 100MB
             update_status(args.project, "Validation", 0, error=f"Repo too large ({repo_size} KB). Limit is 100MB.")
             import sys
             sys.exit(1)
             
        repo = target_dir
    
    if not repo:
        repo = os.getcwd()
        
    run_pipeline(repo, args.pdf, args.start_stage, args.project, source=source)
