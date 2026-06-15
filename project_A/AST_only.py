# import sys
# import json
# from pathlib import Path
# from tree_sitter import Parser
# import tree_sitter_languages as tsl


# # -----------------------------
# # Tree-sitter setup
# # -----------------------------
# PY_LANGUAGE = tsl.get_language("python")

# parser = Parser()
# parser.set_language(PY_LANGUAGE)


# # -----------------------------
# # AST → JSON
# # -----------------------------
# def ast_to_json(node, src_bytes):
#     """
#     Convert Tree-sitter AST node to JSON-serializable dict
#     """
#     return {
#         "type": node.type,
#         "start_byte": node.start_byte,
#         "end_byte": node.end_byte,
#         "text": src_bytes[node.start_byte:node.end_byte]
#         .decode("utf-8", errors="ignore")
#         .strip(),
#         "children": [
#             ast_to_json(child, src_bytes)
#             for child in node.children
#         ],
#     }


# # -----------------------------
# # Parse Python file
# # -----------------------------
# def parse_python_file(path: Path):
#     try:
#         src_bytes = path.read_bytes()
#     except Exception as e:
#         print(f"Error reading file: {e}")
#         sys.exit(1)

#     tree = parser.parse(src_bytes)
#     root = tree.root_node

#     return ast_to_json(root, src_bytes)


# # -----------------------------
# # Main
# # -----------------------------
# def main():
#     if len(sys.argv) != 2:
#         print("Usage: python AST_only.py <python_file>")
#         sys.exit(1)

#     path = Path(sys.argv[1])

#     if not path.exists() or path.suffix != ".py":
#         print("Invalid Python file")
#         sys.exit(1)

#     ast_json = parse_python_file(path)

#     output = {
#         "file": str(path),
#         "ast": ast_json
#     }

#     output_file = path.stem + "_ast.json"

#     with open(output_file, "w", encoding="utf-8") as f:
#         json.dump(output, f, indent=2)

#     print(f"AST saved to {output_file}")


# if __name__ == "__main__":
#     main()




import sys
import json
from pathlib import Path
from tree_sitter import Parser
import tree_sitter_languages as tsl

# -----------------------------
# Tree-sitter setup
# -----------------------------
PY_LANGUAGE = tsl.get_language("python")
parser = Parser()
parser.set_language(PY_LANGUAGE)

# -----------------------------
# Nodes to skip (punctuation, brackets etc.)
# These add noise but carry no semantic meaning
# -----------------------------
SKIP_TYPES = {
    "(", ")", "[", "]", "{", "}", ",", ":", ".", ";",
    "->", "=", "+=", "-=", "*=", "/=",
    "comment",  # optionally keep — set to False below if you want comments
}

KEEP_COMMENTS = False  # set True if you want comments in AST

# -----------------------------
# Node type categories for semantic tagging
# -----------------------------
SEMANTIC_TAGS = {
    "function_definition":        "FUNCTION",
    "async_function_definition":  "ASYNC_FUNCTION",
    "class_definition":           "CLASS",
    "import_statement":           "IMPORT",
    "import_from_statement":      "IMPORT",
    "decorated_definition":       "DECORATOR",
    "return_statement":           "RETURN",
    "assignment":                 "ASSIGN",
    "augmented_assignment":       "ASSIGN",
    "call":                       "CALL",
    "if_statement":               "CONTROL",
    "for_statement":              "LOOP",
    "while_statement":            "LOOP",
    "try_statement":              "ERROR_HANDLING",
    "with_statement":             "CONTEXT_MANAGER",
    "raise_statement":            "RAISE",
    "assert_statement":           "ASSERT",
    "identifier":                 "NAME",
    "string":                     "LITERAL",
    "integer":                    "LITERAL",
    "float":                      "LITERAL",
    "true":                       "LITERAL",
    "false":                      "LITERAL",
    "none":                       "LITERAL",
    "comment":                    "COMMENT",
}

# -----------------------------
# AST → JSON (enriched)
# -----------------------------
def ast_to_json(node, src_bytes, depth=0, parent_type=None):
    node_type = node.type

    # Skip pure punctuation / anonymous noise nodes
    if node_type in SKIP_TYPES:
        return None
    if not KEEP_COMMENTS and node_type == "comment":
        return None
    # Skip unnamed single-char nodes (operators handled elsewhere)
    if not node.is_named and len(node_type) <= 2:
        return None

    text = src_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="ignore").strip()

    # Build children (filter None)
    children = [
        ast_to_json(child, src_bytes, depth + 1, node_type)
        for child in node.children
    ]
    children = [c for c in children if c is not None]

    node_dict = {
        "type":        node_type,
        "tag":         SEMANTIC_TAGS.get(node_type, "OTHER"),
        "named":       node.is_named,
        "depth":       depth,
        "parent_type": parent_type,
        "start_line":  node.start_point[0] + 1,   # 1-indexed
        "end_line":    node.end_point[0] + 1,
        "start_col":   node.start_point[1],
        "end_col":     node.end_point[1],
        "start_byte":  node.start_byte,
        "end_byte":    node.end_byte,
        "line_count":  (node.end_point[0] - node.start_point[0]) + 1,
        "text":        text if len(text) <= 200 else text[:200] + "…",  # cap long texts
        "full_text":   text,   # full regardless of length
        "children":    children,
    }

    # ── Extra semantic metadata per node type ──
    extras = extract_extras(node, src_bytes, node_type)
    if extras:
        node_dict.update(extras)

    return node_dict


# -----------------------------
# Extra semantic info per node
# -----------------------------
def extract_extras(node, src_bytes, node_type):
    extras = {}

    def child_text(n, typ):
        for c in n.children:
            if c.type == typ:
                return src_bytes[c.start_byte:c.end_byte].decode("utf-8", errors="ignore").strip()
        return ""

    def children_of_type(n, typ):
        return [c for c in n.children if c.type == typ]

    if node_type in ("function_definition", "async_function_definition"):
        name = child_text(node, "identifier")
        params_node = next((c for c in node.children if c.type == "parameters"), None)
        params = []
        if params_node:
            for p in params_node.children:
                if p.type in ("identifier", "default_parameter",
                              "typed_parameter", "typed_default_parameter",
                              "list_splat_pattern", "dictionary_splat_pattern"):
                    params.append(src_bytes[p.start_byte:p.end_byte]
                                  .decode("utf-8", errors="ignore").strip())
        # Return type annotation
        return_type = child_text(node, "type") or ""
        # Docstring — first string in body
        body = next((c for c in node.children if c.type == "block"), None)
        docstring = ""
        if body and body.children:
            first = body.children[0]
            if first.type == "expression_statement" and first.children:
                inner = first.children[0]
                if inner.type == "string":
                    docstring = src_bytes[inner.start_byte:inner.end_byte]\
                        .decode("utf-8", errors="ignore").strip().strip('"""').strip("'''").strip()
        extras["function_name"]  = name
        extras["parameters"]     = params
        extras["param_count"]    = len(params)
        extras["return_type"]    = return_type
        extras["docstring"]      = docstring
        extras["is_async"]       = node_type == "async_function_definition"

    elif node_type == "class_definition":
        name = child_text(node, "identifier")
        # Base classes
        arg_list = next((c for c in node.children if c.type == "argument_list"), None)
        bases = []
        if arg_list:
            bases = [src_bytes[c.start_byte:c.end_byte].decode("utf-8", errors="ignore").strip()
                     for c in arg_list.children if c.is_named]
        # Methods inside
        block = next((c for c in node.children if c.type == "block"), None)
        methods = []
        if block:
            for c in block.children:
                if c.type in ("function_definition", "async_function_definition"):
                    methods.append(child_text(c, "identifier"))
        extras["class_name"]   = name
        extras["base_classes"] = bases
        extras["methods"]      = methods
        extras["method_count"] = len(methods)

    elif node_type in ("import_statement", "import_from_statement"):
        text_full = src_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="ignore").strip()
        extras["import_text"] = text_full

    elif node_type == "call":
        # Capture what function is being called
        func_node = node.children[0] if node.children else None
        if func_node:
            extras["callee"] = src_bytes[func_node.start_byte:func_node.end_byte]\
                .decode("utf-8", errors="ignore").strip()

    return extras


# -----------------------------
# High-level structure summary
# (separate from AST, for quick overview)
# -----------------------------
def extract_summary(ast_root, src_bytes):
    summary = {
        "imports":   [],
        "classes":   [],
        "functions": [],
        "calls":     [],
    }

    def walk(node):
        t = node.get("type", "")
        if t in ("import_statement", "import_from_statement"):
            summary["imports"].append(node.get("import_text", node.get("text", "")))
        elif t == "class_definition":
            summary["classes"].append({
                "name":         node.get("class_name", ""),
                "bases":        node.get("base_classes", []),
                "methods":      node.get("methods", []),
                "method_count": node.get("method_count", 0),
                "start_line":   node.get("start_line"),
                "end_line":     node.get("end_line"),
                "line_count":   node.get("line_count"),
            })
        elif t in ("function_definition", "async_function_definition"):
            if node.get("parent_type") not in ("block",):  # top-level only
                summary["functions"].append({
                    "name":        node.get("function_name", ""),
                    "params":      node.get("parameters", []),
                    "return_type": node.get("return_type", ""),
                    "is_async":    node.get("is_async", False),
                    "start_line":  node.get("start_line"),
                    "end_line":    node.get("end_line"),
                    "docstring":   node.get("docstring", ""),
                })
        for child in node.get("children", []):
            walk(child)

    walk(ast_root)
    return summary


# -----------------------------
# Parse Python file
# -----------------------------
def parse_python_file(path: Path):
    try:
        src_bytes = path.read_bytes()
    except Exception as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        sys.exit(1)

    tree   = parser.parse(src_bytes)
    root   = tree.root_node

    ast    = ast_to_json(root, src_bytes)
    summary = extract_summary(ast, src_bytes)

    # Stats
    total_lines = src_bytes.decode("utf-8", errors="ignore").count("\n") + 1
    stats = {
        "total_lines":     total_lines,
        "import_count":    len(summary["imports"]),
        "class_count":     len(summary["classes"]),
        "function_count":  len(summary["functions"]),
        "total_methods":   sum(c["method_count"] for c in summary["classes"]),
    }

    return ast, summary, stats


# -----------------------------
# Main
# -----------------------------
def main():
    if len(sys.argv) != 2:
        print("Usage: python AST_only.py <python_file>")
        sys.exit(1)

    path = Path(sys.argv[1])

    if not path.exists() or path.suffix != ".py":
        print("Invalid Python file", file=sys.stderr)
        sys.exit(1)

    ast, summary, stats = parse_python_file(path)

    output = {
        "file":    str(path),
        "stats":   stats,
        "summary": summary,
        "ast":     ast,
    }

    output_file = Path(path.stem + "_ast.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"AST saved to {output_file}")
    print(f"  Lines     : {stats['total_lines']}")
    print(f"  Imports   : {stats['import_count']}")
    print(f"  Classes   : {stats['class_count']}")
    print(f"  Functions : {stats['function_count']}")
    print(f"  Methods   : {stats['total_methods']}")


if __name__ == "__main__":
    main()