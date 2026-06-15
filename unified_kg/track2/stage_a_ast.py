import os
import hashlib
import datetime
import re
from pathlib import Path
import tree_sitter
import tree_sitter_python as tspy
from neo4j_driver import driver
import config

# Initialize Parser
PY_LANGUAGE = tree_sitter.Language(tspy.language())
parser = tree_sitter.Parser(PY_LANGUAGE)

def compute_lineage_id(body_text):
    # Strip comments and normalize whitespace
    # Simple regex for comments (Python)
    no_comments = re.sub(r'#.*', '', body_text)
    normalized = " ".join(no_comments.split())
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()

def get_node_text(node, source_bytes):
    return source_bytes[node.start_byte:node.end_byte].decode('utf-8', errors='ignore')

def extract_ast(file_path):
    with open(file_path, "rb") as f:
        source_bytes = f.read()
    
    tree = parser.parse(source_bytes)
    root_node = tree.root_node
    
    file_path_rel = os.path.relpath(file_path, start=config.BASE_DIR)
    file_hash = hashlib.sha256(source_bytes).hexdigest()
    file_mtime = datetime.datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()

    # Upsert File Node
    driver.upsert_node("File", {"id": f"file:{file_path_rel}"}, {
        "path": file_path_rel,
        "hash": file_hash,
        "last_modified": file_mtime
    })

    functions = []
    
    def walk(node):
        if node.type == 'function_definition':
            name_node = node.child_by_field_name('name')
            if name_node:
                name = get_node_text(name_node, source_bytes)
                body = get_node_text(node, source_bytes)
                lineage_id = compute_lineage_id(body)
                
                # Extract Docstring
                docstring = ""
                body_node = node.child_by_field_name('body')
                if body_node and body_node.children:
                    first_child = body_node.children[0]
                    if first_child.type == 'expression_statement':
                        expr = first_child.children[0]
                        if expr.type == 'string':
                            docstring = get_node_text(expr, source_bytes).strip('"\'')

                fn_data = {
                    "id": f"fn:{file_path_rel}::{name}",
                    "name": name,
                    "signature": get_node_text(node.child_by_field_name('parameters'), source_bytes) if node.child_by_field_name('parameters') else "",
                    "docstring": docstring,
                    "lineage_id": lineage_id,
                    "file": file_path_rel,
                    "line_start": node.start_point[0] + 1,
                    "line_end": node.end_point[0] + 1,
                    "body": body # needed for lineage check
                }
                
                # Rename detection (scoped to same file for accuracy)
                existing = driver.run_query(
                    "MATCH (fn:Function {lineage_id: $lineage_id, file: $file}) RETURN fn",
                    {"lineage_id": lineage_id, "file": file_path_rel}
                )
                
                if existing:
                    old_fn = existing[0]['fn']
                    if old_fn['name'] != name:
                        prev_names = old_fn.get('previous_names', [])
                        if old_fn['name'] not in prev_names:
                            prev_names.append(old_fn['name'])
                        
                        driver.upsert_node("Function", {"id": old_fn['id']}, {
                            "name": name,
                            "id": fn_data["id"],
                            "previous_names": prev_names,
                            "line_start": fn_data["line_start"],
                            "line_end": fn_data["line_end"]
                        })
                        # Update the ID in the local data to reflect the merge
                        fn_data["id"] = old_fn['id']
                    else:
                        driver.upsert_node("Function", {"id": fn_data["id"]}, fn_data)
                else:
                    driver.upsert_node("Function", {"id": fn_data["id"]}, fn_data)
                
                driver.upsert_edge(fn_data["id"], f"file:{file_path_rel}", "DEFINED_IN")
                functions.append(fn_data)

        for child in node.children:
            walk(child)

    walk(root_node)
    return functions

def run(repo_path):
    all_functions = []
    for root, _, files in os.walk(repo_path):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                all_functions.extend(extract_ast(path))
    return all_functions
