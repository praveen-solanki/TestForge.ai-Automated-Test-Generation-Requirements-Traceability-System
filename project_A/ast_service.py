from flask import Flask, jsonify
import subprocess
import json
import os
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from rtm_generator import read_requirements, extract_tests_from_dir, embed
from pathlib import Path

app = Flask(__name__)

# ===== CONFIG =====
PYTHON       = "/home/olj3kor/praveen/rag_env/bin/python"
SCRIPT_PATH  = "/home/olj3kor/praveen/N8N"
PROJECT_PATH = "/home/olj3kor/praveen/Complete_Repo/TB_Project"
OUTPUT_PATH  = SCRIPT_PATH

OLD_FILE     = f"{PROJECT_PATH}/gradio_app.py"
NEW_FILE     = f"{PROJECT_PATH}/gradio_app_changed.py"
OLD_AST_FILE = f"{OUTPUT_PATH}/gradio_app_ast.json"
NEW_AST_FILE = f"{OUTPUT_PATH}/gradio_app_changed_ast.json"

REQ_FILE      = f"{SCRIPT_PATH}/REQ_style_doc.txt"
TEST_ROOT     = f"{PROJECT_PATH}/tests"
TOP_K         = 3
SIM_THRESHOLD = 0.70

# ==============================
# HELPERS
# ==============================

def run_old_ast():
    subprocess.run([PYTHON, f"{SCRIPT_PATH}/AST_only.py", OLD_FILE], check=True)

def run_new_ast():
    subprocess.run([PYTHON, f"{SCRIPT_PATH}/AST_only.py", NEW_FILE], check=True)

def run_diff():
    result = subprocess.run(
        [PYTHON, f"{SCRIPT_PATH}/get_diff.py", OLD_AST_FILE, NEW_AST_FILE],
        capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)

def load_json(path):
    with open(path) as f:
        return json.load(f)

# ==============================
# ENDPOINTS
# ==============================

@app.route("/old-ast")
def old_ast():
    run_old_ast()
    return jsonify(load_json(OLD_AST_FILE))


@app.route("/new-ast")
def new_ast():
    run_new_ast()
    return jsonify(load_json(NEW_AST_FILE))


@app.route("/diff")
def diff():
    run_old_ast()
    run_new_ast()
    return jsonify(run_diff())


@app.route("/rtm")
def rtm():
    req_ids,  req_texts  = read_requirements(REQ_FILE)
    test_ids, test_texts = extract_tests_from_dir(TEST_ROOT)

    if not req_texts or not test_texts:
        return jsonify({"error": "No requirements or tests found"}), 400

    req_embeddings  = embed(req_texts)
    test_embeddings = embed(test_texts)

    similarity_matrix = cosine_similarity(req_embeddings, test_embeddings)

    result = {}
    for i, req_id in enumerate(req_ids):
        sims        = similarity_matrix[i]
        top_indices = np.argsort(sims)[::-1][:TOP_K]
        matched     = [
            {"test_id": test_ids[j], "score": round(float(sims[j]), 3)}
            for j in top_indices if sims[j] >= SIM_THRESHOLD
        ]
        result[req_id] = {
            "requirement": req_texts[i],
            "status":      "COVERED" if matched else "NOT COVERED",
            "tests":       matched
        }

    return jsonify(result)


@app.route("/impact")
def impact():
    """
    Runs impact_analysis_when_changes.py on the changed file.
    Tries to find the most relevant changed function from the diff.
    GET http://localhost:8001/impact
    """
    try:
        # ── Try to find the changed function name from the diff ──
        changed_fn_arg = None
        try:
            diff_data = run_diff()
            removed = diff_data.get("removed", [])
            # Extract function names from removed paths like:
            # /module/function_definition[forward]/block/...
            import re
            for path in removed:
                m = re.search(r'function_definition\[([^\]]+)\]', path)
                if m:
                    changed_fn_arg = m.group(1)
                    break
        except Exception:
            pass

        cmd = [PYTHON, f"{SCRIPT_PATH}/impact_analysis_when_changes.py", NEW_FILE]
        if changed_fn_arg:
            cmd.append(changed_fn_arg)

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=SCRIPT_PATH
        )

        if result.returncode != 0:
            return jsonify({
                "error": result.stderr.strip(),
                "changed_function": None,
                "impact": {},
                "graph": {"nodes": [], "edges": []},
                "functions": {}
            }), 500

        data = json.loads(result.stdout)
        return jsonify(data)

    except Exception as e:
        return jsonify({
            "error": str(e),
            "changed_function": None,
            "impact": {},
            "graph": {"nodes": [], "edges": []},
            "functions": {}
        }), 500

@app.route("/semantic-diff")
def semantic_diff():
    try:
        # Load both AST files
        old_ast = load_json(OLD_AST_FILE)
        new_ast = load_json(NEW_AST_FILE)

        # Extract function source texts from AST
        def extract_functions(ast_node):
            funcs = {}
            def walk(node):
                if not isinstance(node, dict):
                    return
                if node.get("type") == "function_definition":
                    children = node.get("children", [])
                    name_node = next((c for c in children if c.get("type") == "identifier"), None)
                    if name_node:
                        funcs[name_node["text"]] = node.get("text", "")
                for child in node.get("children", []):
                    walk(child)
            walk(ast_node)
            return funcs

        old_funcs = extract_functions(old_ast)
        new_funcs = extract_functions(new_ast)

        # Only compare functions that exist in both
        common = set(old_funcs.keys()) & set(new_funcs.keys())
        if not common:
            return jsonify({"results": [], "error": "no common functions found"})

        names   = list(common)
        old_texts = [old_funcs[n] for n in names]
        new_texts = [new_funcs[n] for n in names]

        # Reuse your existing embed() function
        old_embeddings = embed(old_texts)
        new_embeddings = embed(new_texts)

        results = []
        for i, name in enumerate(names):
            sim = float(cosine_similarity(
                [old_embeddings[i]],
                [new_embeddings[i]]
            )[0][0])

            if sim >= 0.95:
                severity = "identical"
            elif sim >= 0.85:
                severity = "minor"
            elif sim >= 0.70:
                severity = "moderate"
            else:
                severity = "major"

            results.append({
                "function": name,
                "similarity": round(sim, 4),
                "severity": severity
            })

        # Sort by most changed first
        results.sort(key=lambda x: x["similarity"])
        return jsonify({"results": results})

    except Exception as e:
        return jsonify({"error": str(e), "results": []}), 500
    
@app.route("/generate-tests", methods=["GET", "POST"])
def generate_tests():
    try:
        import requests as req

        # Step 1: get changed function source
        diff_data = run_diff()
        removed   = diff_data.get("removed", [])

        changed_fn = None
        for path in removed:
            if "function_definition" in path:
                # fallback: pick first function name from NEW AST
                new_ast = load_json(NEW_AST_FILE)
                def extract_first_function(node):
                    if not isinstance(node, dict):
                        return None
                    if node.get("type") == "function_definition":
                        children = node.get("children", [])
                        name_node = next((c for c in children if c.get("type") == "identifier"), None)
                        if name_node:
                            return name_node["text"]
                    for child in node.get("children", []):
                        result = extract_first_function(child)
                        if result:
                            return result
                    return None

                changed_fn = extract_first_function(new_ast)
                break

        # Step 2: get function source from new AST
        new_ast = load_json(NEW_AST_FILE)
        def find_function_source(node, target):
            if not isinstance(node, dict):
                return None
            if node.get("type") == "function_definition":
                children = node.get("children", [])
                name_node = next((c for c in children if c.get("type") == "identifier"), None)
                if name_node and name_node.get("text") == target:
                    return node.get("text", "")
            for child in node.get("children", []):
                result = find_function_source(child, target)
                if result:
                    return result
            return None

        fn_source = find_function_source(new_ast, changed_fn) if changed_fn else ""

        # Step 3: get uncovered requirements from RTM
        req_ids, req_texts = read_requirements(REQ_FILE)
        test_ids, test_texts = extract_tests_from_dir(TEST_ROOT)
        req_embeddings  = embed(req_texts)
        test_embeddings = embed(test_texts)
        sim_matrix = cosine_similarity(req_embeddings, test_embeddings)

        uncovered = []
        for i, req_id in enumerate(req_ids):
            sims = sim_matrix[i]
            top  = np.argsort(sims)[::-1][:TOP_K]
            if not any(sims[j] >= SIM_THRESHOLD for j in top):
                uncovered.append(f"{req_id}: {req_texts[i]}")

        # Step 4: load 2 existing test examples for few-shot
        examples = ""
        test_files = list(Path(TEST_ROOT).rglob("test_*.py"))[:2]
        for tf in test_files:
            examples += f"\n# Example from {tf.name}:\n"
            examples += tf.read_text(encoding="utf-8")[:800]

        # Step 5: build prompt and call Ollama
        prompt = f"""You are a Python test engineer working with pytest.

CHANGED FUNCTION SOURCE CODE:
```python
{fn_source or "# function source not found"}
```

UNCOVERED REQUIREMENTS (write tests for these):
{chr(10).join(uncovered[:10])}

EXISTING TEST STYLE EXAMPLES:
{examples}

Write pytest test cases that cover the uncovered requirements above.
- Use the same style as the examples
- Import what is needed
- Each test function must start with test_
- Output ONLY valid Python code, no explanation, no markdown
"""

        response = req.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3",
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )
        generated_code = response.json().get("response", "")

        # Step 6: save to tests folder
        out_path = Path(TEST_ROOT) / "generated" / "test_generated.py"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(generated_code, encoding="utf-8")

        return jsonify({
            "status": "success",
            "changed_function": changed_fn,
            "uncovered_count": len(uncovered),
            "saved_to": str(out_path),
            "generated_code": generated_code
        })

    except Exception as e:
        return jsonify({"error": str(e), "status": "failed"}), 500
# ==============================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001)