import json
import sys
from typing import Dict, List

# ------------------------------------------------
# AST Indexing
# ------------------------------------------------

def index_ast(node: Dict, path: str = "", index=None):
    """
    Flatten AST into a path → node mapping
    """
    if index is None:
        index = {}

    label = node["type"]

    # Add identifier name for stability
    if node["type"] == "identifier" and node.get("text"):
        label += f"[{node['text']}]"

    current_path = f"{path}/{label}"

    index[current_path] = {
        "type": node["type"],
        "text": node.get("text", "").strip()
    }

    for child in node.get("children", []):
        index_ast(child, current_path, index)

    return index

# ------------------------------------------------
# AST Diff
# ------------------------------------------------

def diff_ast(old_ast: Dict, new_ast: Dict):
    old_index = index_ast(old_ast)
    new_index = index_ast(new_ast)

    added = []
    removed = []
    modified = []

    # Removed / Modified
    for path, old_node in old_index.items():
        if path not in new_index:
            removed.append(path)
        else:
            new_node = new_index[path]
            if old_node["text"] != new_node["text"]:
                modified.append(path)

    # Added
    for path in new_index:
        if path not in old_index:
            added.append(path)

    return {
        "added": sorted(added),
        "removed": sorted(removed),
        "modified": sorted(modified)
    }

# ------------------------------------------------
# Function Change Detection
# ------------------------------------------------

def extract_function_name(path: str):
    """
    Extract function name from AST path
    """
    parts = path.split("/")
    for p in parts:
        if p.startswith("function_definition"):
            return None
        if p.startswith("identifier["):
            return p.replace("identifier[", "").replace("]", "")
    return None


def find_changed_functions(diff: Dict):
    functions = set()

    for category in ("added", "removed", "modified"):
        for path in diff[category]:
            if "function_definition" in path:
                name = extract_function_name(path)
                if name:
                    functions.add(name)

    return sorted(functions)

# ------------------------------------------------
# Main
# ------------------------------------------------

def main():
    if len(sys.argv) != 3:
        print("Usage: python ast_diff.py old_ast.json new_ast.json")
        sys.exit(1)

    old_path, new_path = sys.argv[1], sys.argv[2]

    with open(old_path, "r", encoding="utf-8") as f:
        old_data = json.load(f)

    with open(new_path, "r", encoding="utf-8") as f:
        new_data = json.load(f)

    old_ast = old_data["ast"]
    new_ast = new_data["ast"]

    diff = diff_ast(old_ast, new_ast)
    changed_functions = find_changed_functions(diff)

    output = {
        "summary": {
            "added": len(diff["added"]),
            "removed": len(diff["removed"]),
            "modified": len(diff["modified"])
        },
        "changed_functions": changed_functions,
        "diff": diff
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
