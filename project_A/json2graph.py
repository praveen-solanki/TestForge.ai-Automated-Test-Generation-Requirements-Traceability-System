import json
import sys

def confidence_color(conf):
    if conf >= 0.9:
        return "orange"
    if conf >= 0.5:
        return "yellow"
    return "gray"

def main():
    if len(sys.argv) != 2:
        print("Usage: python json_to_graphviz.py output.json")
        sys.exit(1)

    data = json.load(open(sys.argv[1]))

    changed = data["changed_function"]
    impact = data["impact"]
    graph = data["graph"]

    print("digraph CallGraph {")
    print("  rankdir=LR;")
    print("  node [shape=box style=filled fontname=Helvetica];")

    # Nodes
    for node in graph["nodes"]:
        if node == changed:
            print(f'  "{node}" [fillcolor=red];')
        elif node in impact:
            print(f'  "{node}" [fillcolor=orange];')
        else:
            print(f'  "{node}" [fillcolor=lightgray];')

    # Edges
    for edge in graph["edges"]:
        print(f'  "{edge["from"]}" -> "{edge["to"]}";')

    print("}")

if __name__ == "__main__":
    main()
