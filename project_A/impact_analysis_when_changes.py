
# can run it if you want to see the call graph + impact analysis for the functions you changed.

import sys
import json
from pathlib import Path
from tree_sitter import Parser
import tree_sitter_languages as tsl
import networkx as nx

# -----------------------------
# Tree-sitter setup
# -----------------------------
PY_LANGUAGE = tsl.get_language("python")

parser = Parser()
parser.set_language(PY_LANGUAGE)

# -----------------------------
# Queries
# -----------------------------
Q_FUNC_DEFS = PY_LANGUAGE.query("""
(function_definition
    name: (identifier) @func.name
)
""")

Q_CALLS = PY_LANGUAGE.query("""
(call
    function: (identifier) @call.name
)
(call
    function: (attribute
        attribute: (identifier) @call.name
    )
)
""")

# -----------------------------
# Helpers
# -----------------------------
def safe_captures(query, node, src_bytes):
    try:
        caps = query.captures(node, src_bytes)
    except TypeError:
        caps = query.captures(node)

    for n, cap in caps:
        text = src_bytes[n.start_byte:n.end_byte].decode("utf-8", errors="ignore")
        yield cap, text, n


# -----------------------------
# AST → JSON
# -----------------------------
def ast_to_json(node, src_bytes):
    return {
        "type": node.type,
        "start_byte": node.start_byte,
        "end_byte": node.end_byte,
        "text": src_bytes[node.start_byte:node.end_byte]
        .decode("utf-8", errors="ignore")
        .strip(),
        "children": [
            ast_to_json(child, src_bytes)
            for child in node.children
        ],
    }


# -----------------------------
# Parse file
# -----------------------------
def parse_python_file(path: Path):
    src = path.read_text(encoding="utf-8")
    src_bytes = src.encode("utf-8")

    tree = parser.parse(src_bytes)
    root = tree.root_node

    ast_json = ast_to_json(root, src_bytes)

    functions = {}

    for cap, text, node in safe_captures(Q_FUNC_DEFS, root, src_bytes):
        if cap == "func.name":
            functions[text] = {
                "calls": []
            }

    for cap, text, node in safe_captures(Q_CALLS, root, src_bytes):
        parent = node
        while parent:
            if parent.type == "function_definition":
                name_node = parent.child_by_field_name("name")
                fn = src_bytes[
                    name_node.start_byte:name_node.end_byte
                ].decode()
                if fn in functions:
                    functions[fn]["calls"].append(text)
                break
            parent = parent.parent

    return ast_json, functions


# -----------------------------
# Graph
# -----------------------------
def build_call_graph(functions):
    g = nx.DiGraph()

    for fn in functions:
        g.add_node(fn)

    for fn, data in functions.items():
        for callee in data["calls"]:
            if callee in functions:
                g.add_edge(fn, callee, type="CALLS")

    return g


def graph_to_json(g: nx.DiGraph):
    return {
        "nodes": list(g.nodes),
        "edges": [
            {
                "from": u,
                "to": v,
                "type": d.get("type")
            }
            for u, v, d in g.edges(data=True)
        ]
    }


# -----------------------------
# Impact Analysis
# -----------------------------
def analyze_impact(call_graph, changed_fn):
    reversed_graph = call_graph.reverse(copy=True)
    impact = {}

    if changed_fn not in reversed_graph:
        return impact

    callers = nx.descendants(reversed_graph, changed_fn)

    for caller in callers:
        try:
            paths = nx.all_shortest_paths(
                reversed_graph, changed_fn, caller
            )
            entries = []
            for p in paths:
                p = list(reversed(p))
                hops = len(p) - 1
                confidence = round(1 / hops, 2)

                entries.append({
                    "path": p,
                    "hops": hops,
                    "confidence": confidence
                })

            impact[caller] = entries
        except nx.NetworkXNoPath:
            continue

    return impact


# -----------------------------
# Main
# -----------------------------
def main():
    if len(sys.argv) < 2:
        print("Usage: python cai_single_file_runner.py test.py")
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.exists():
        print("File not found")
        sys.exit(1)

    ast_json, functions = parse_python_file(path)
    graph = build_call_graph(functions)

    if not functions:
        changed_fn = None
        impact = {}
    else:
        # changed_fn = list(functions.keys())[0]
        # impact = analyze_impact(graph, changed_fn)
        # pick the function with the most internal calls — most likely the changed one
        # or accept it as a command line argument
        if len(sys.argv) >= 3:
            changed_fn = sys.argv[2]  # optional: pass function name explicitly
        else:
            # pick function with most calls as best guess for "most changed"
            changed_fn = max(functions.keys(), 
                            key=lambda f: len(functions[f]["calls"]), 
                            default=list(functions.keys())[0] if functions else None)

        impact = analyze_impact(graph, changed_fn) if changed_fn else {}

    output = {
        "file": str(path),
        "ast": ast_json,
        "functions": functions,
        "graph": graph_to_json(graph),
        "changed_function": changed_fn,
        "impact": impact
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()




# import sys
# from pathlib import Path
# from tree_sitter import Parser
# import tree_sitter_languages as tsl
# import networkx as nx

# # -----------------------------
# # Tree-sitter setup
# # -----------------------------
# PY_LANGUAGE = tsl.get_language("python")

# parser = Parser()
# parser.set_language(PY_LANGUAGE)

# # -----------------------------
# # Queries
# # -----------------------------
# Q_FUNC_DEFS = PY_LANGUAGE.query(r"""
# (function_definition
#     name: (identifier) @func.name
# ) @func.def
# """)

# Q_CALLS = PY_LANGUAGE.query(r"""
# (call
#     function: (identifier) @call.name
# )
# (call
#     function: (attribute
#         attribute: (identifier) @call.name
#     )
# )
# """)

# # -----------------------------
# # Helpers
# # -----------------------------
# def safe_captures(query, node, src_bytes):
#     try:
#         caps = query.captures(node, src_bytes)
#     except TypeError:
#         caps = query.captures(node)

#     for n, cap in caps:
#         text = src_bytes[n.start_byte:n.end_byte].decode("utf-8", errors="ignore")
#         yield cap, text, n


# def parse_python_file(path: Path):
#     src = path.read_text(encoding="utf-8")
#     src_bytes = src.encode("utf-8")

#     tree = parser.parse(src_bytes)
#     root = tree.root_node

#     functions = {}

#     # ---- function definitions ----
#     for cap, text, node in safe_captures(Q_FUNC_DEFS, root, src_bytes):
#         if cap == "func.name":
#             functions[text] = {
#                 "node": node.parent,
#                 "calls": []
#             }

#     # ---- function calls ----
#     for cap, text, node in safe_captures(Q_CALLS, root, src_bytes):
#         parent = node
#         while parent:
#             if parent.type == "function_definition":
#                 fn_node = parent.child_by_field_name("name")
#                 if fn_node:
#                     fn_name = src_bytes[
#                         fn_node.start_byte:fn_node.end_byte
#                     ].decode()
#                     functions[fn_name]["calls"].append(text)
#                 break
#             parent = parent.parent

#     return functions


# def build_call_graph(functions):
#     g = nx.DiGraph()
#     for fn, data in functions.items():
#         g.add_node(fn)
#         for called in data["calls"]:
#             g.add_edge(fn, called)
#     return g


# # -----------------------------
# # Impact Analysis (EXPLAINABLE)
# # -----------------------------
# def analyze_impact(call_graph, changed_fn):
#     """
#     Returns:
#     {
#       impacted_fn: [
#          {
#            path: [...],
#            hops: int,
#            confidence: float
#          }
#       ]
#     }
#     """
#     impact_report = {}

#     # Reverse graph: callee → callers
#     reversed_graph = call_graph.reverse(copy=True)

#     if changed_fn not in reversed_graph:
#         return impact_report

#     # All callers (direct + transitive)
#     callers = nx.descendants(reversed_graph, changed_fn)

#     for caller in callers:
#         paths = []
#         try:
#             all_paths = nx.all_shortest_paths(
#                 reversed_graph, changed_fn, caller
#             )
#             for path in all_paths:
#                 path = list(reversed(path))  # caller → ... → changed
#                 hops = len(path) - 1
#                 confidence = round(1 / hops, 2) if hops > 0 else 1.0

#                 paths.append({
#                     "path": path,
#                     "hops": hops,
#                     "confidence": confidence
#                 })
#         except nx.NetworkXNoPath:
#             continue

#         impact_report[caller] = paths

#     return impact_report


# # -----------------------------
# # Main
# # -----------------------------
# def main():
#     if len(sys.argv) != 2:
#         print("Usage: python cai_single_file_runner.py test.py")
#         sys.exit(1)

#     path = Path(sys.argv[1])
#     if not path.exists():
#         print("File not found:", path)
#         sys.exit(1)

#     functions = parse_python_file(path)
#     graph = build_call_graph(functions)

#     print("\n🔧 Functions:")
#     for fn in functions:
#         print(" ", fn)

#     if not functions:
#         print("\nNo functions found.")
#         return

#     # Demo: pick first function as changed
#     changed_fn = list(functions.keys())[0]

#     impact = analyze_impact(graph, changed_fn)

#     print(f"\n🔥 Changed function: {changed_fn}")
#     print("\n📍 Impacted callers (excluding changed function):")

#     if not impact:
#         print("  None")
#         return

#     for caller, paths in impact.items():
#         print(f"\n• {caller}")
#         for p in paths:
#             because = " → ".join(p["path"])
#             print(f"    Because: {because}")
#             print(f"    Hops: {p['hops']} | Confidence: {p['confidence']}")


# if __name__ == "__main__":
#     main()
