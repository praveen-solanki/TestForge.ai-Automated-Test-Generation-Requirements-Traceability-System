# from sentence_transformers import SentenceTransformer
# from sklearn.metrics.pairwise import cosine_similarity
# import json
# import numpy as np

# # -----------------------------
# # 1. Read input files
# # -----------------------------

# def read_file(path):
#     ids, texts = [], []
#     with open(path, "r", encoding="utf-8") as f:
#         for line in f:
#             if "|" not in line:
#                 continue
#             _id, text = line.split("|", 1)
#             ids.append(_id.strip())
#             texts.append(text.strip())
#     return ids, texts


# # req_ids, req_texts = read_file("requirement_doc.txt")
# req_ids, req_texts = read_file("REQ_style_doc.txt")
# test_ids, test_texts = read_file("test.txt")

# # -----------------------------
# # 2. Load BGE model correctly
# # -----------------------------

# model = SentenceTransformer("BAAI/bge-base-en-v1.5")

# def embed(texts):
#     texts = [
#         "Represent this sentence for searching relevant passages: " + t
#         for t in texts
#     ]
#     return model.encode(texts, normalize_embeddings=True)

# req_embeddings = embed(req_texts)
# test_embeddings = embed(test_texts)

# # -----------------------------
# # 3. Cosine Similarity Search
# # -----------------------------

# similarity_matrix = cosine_similarity(req_embeddings, test_embeddings)
# # shape = (num_requirements, num_tests)

# TOP_K = 3
# SIM_THRESHOLD = 0.70

# rtm = {}

# for i, req_id in enumerate(req_ids):
#     sims = similarity_matrix[i]

#     # get top-K indices sorted by similarity
#     top_indices = np.argsort(sims)[::-1][:TOP_K]

#     matched_tests = []
#     for j in top_indices:
#         score = sims[j]
#         if score >= SIM_THRESHOLD:
#             matched_tests.append({
#                 "test_id": test_ids[j],
#                 "score": round(float(score), 3)
#             })

#     rtm[req_id] = {
#         "requirement": req_texts[i],
#         "status": "COVERED" if matched_tests else "NOT COVERED",
#         "tests": matched_tests
#     }

# # -----------------------------
# # 4. Save output
# # -----------------------------

# with open("rtm_output.json", "w", encoding="utf-8") as f:
#     json.dump(rtm, f, indent=2)

# print("✅ RTM generated successfully → rtm_output.json")


import os
import ast
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# --------------------------------------------------
# 1. Read Requirement File
# --------------------------------------------------

def read_requirements(path):
    ids, texts = [], []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if "|" not in line:
                continue
            _id, text = line.split("|", 1)
            ids.append(_id.strip())
            texts.append(text.strip())
    return ids, texts


# --------------------------------------------------
# 2. Extract Semantic Meaning from Test Code
# --------------------------------------------------

class TestExtractor(ast.NodeVisitor):
    def __init__(self, file_path):
        self.file_path = file_path
        self.tests = []

    def visit_FunctionDef(self, node):
        if node.name.startswith("test_"):
            parts = []

            # test name
            parts.append(node.name.replace("_", " "))

            # docstring
            doc = ast.get_docstring(node)
            if doc:
                parts.append(doc)

            # assertions
            for stmt in ast.walk(node):
                if isinstance(stmt, ast.Assert):
                    parts.append(ast.unparse(stmt.test))

                if isinstance(stmt, ast.Call):
                    if isinstance(stmt.func, ast.Attribute):
                        parts.append(stmt.func.attr)
                    elif isinstance(stmt.func, ast.Name):
                        parts.append(stmt.func.id)

            semantic_text = " ".join(parts)

            self.tests.append({
                "test_id": f"{self.file_path}::{node.name}",
                "text": semantic_text
            })

        self.generic_visit(node)


def extract_tests_from_dir(test_root="tests"):
    test_ids, test_texts = [], []

    for root, _, files in os.walk(test_root):
        for file in files:
            if file.startswith("test_") and file.endswith(".py"):
                path = os.path.join(root, file)

                with open(path, "r", encoding="utf-8") as f:
                    tree = ast.parse(f.read())

                extractor = TestExtractor(path)
                extractor.visit(tree)

                for t in extractor.tests:
                    test_ids.append(t["test_id"])
                    test_texts.append(t["text"])

    return test_ids, test_texts


# --------------------------------------------------
# 3. Load Model + Embedding
# --------------------------------------------------

model = SentenceTransformer("BAAI/bge-base-en-v1.5")

def embed(texts):
    texts = [
        "Represent this sentence for searching relevant passages: " + t
        for t in texts
    ]
    return model.encode(texts, normalize_embeddings=True)


# --------------------------------------------------
# 4. Pipeline Execution
# --------------------------------------------------

# req_ids, req_texts = read_requirements("REQ_style_doc.txt")
# test_ids, test_texts = extract_tests_from_dir(r"C:\Users\OLJ3KOR\Desktop\bosch\Dummy-Repo\TB\tests")

import sys

req_file  = sys.argv[1] if len(sys.argv) > 1 else "/home/olj3kor/praveen/N8N/REQ_style_doc.txt"
test_root = sys.argv[2] if len(sys.argv) > 2 else "/home/olj3kor/praveen/Complete_Repo/TB_Project/tests"

req_ids, req_texts   = read_requirements(req_file)
test_ids, test_texts = extract_tests_from_dir(test_root)

req_embeddings = embed(req_texts)
test_embeddings = embed(test_texts)

similarity_matrix = cosine_similarity(req_embeddings, test_embeddings)

TOP_K = 3
SIM_THRESHOLD = 0.70

rtm = {}

for i, req_id in enumerate(req_ids):
    sims = similarity_matrix[i]
    top_indices = np.argsort(sims)[::-1][:TOP_K]

    matched_tests = []
    for j in top_indices:
        if sims[j] >= SIM_THRESHOLD:
            matched_tests.append({
                "test_id": test_ids[j],
                "score": round(float(sims[j]), 3)
            })

    rtm[req_id] = {
        "requirement": req_texts[i],
        "status": "COVERED" if matched_tests else "NOT COVERED",
        "tests": matched_tests
    }


# --------------------------------------------------
# 5. Save RTM
# --------------------------------------------------

with open("rtm_output_code.json", "w", encoding="utf-8") as f:
    json.dump(rtm, f, indent=2)

print("✅ RTM generated from test CODE → rtm_output_code.json")
