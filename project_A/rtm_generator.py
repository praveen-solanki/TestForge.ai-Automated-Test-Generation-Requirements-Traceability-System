# import os
# import ast
# import numpy as np
# from sentence_transformers import SentenceTransformer
# from sklearn.metrics.pairwise import cosine_similarity

# model = SentenceTransformer("BAAI/bge-base-en-v1.5")

# def embed(texts):
#     texts = ["Represent this sentence for searching relevant passages: " + t for t in texts]
#     return model.encode(texts, normalize_embeddings=True)

# def read_requirements(path):
#     ids, texts = [], []
#     with open(path, "r", encoding="utf-8") as f:
#         for line in f:
#             if "|" not in line:
#                 continue
#             _id, text = line.split("|", 1)
#             ids.append(_id.strip())
#             texts.append(text.strip())
#     return ids, texts

# class TestExtractor(ast.NodeVisitor):
#     def __init__(self, file_path):
#         self.file_path = file_path
#         self.tests = []

#     def visit_FunctionDef(self, node):
#         if node.name.startswith("test_"):
#             parts = [node.name.replace("_", " ")]
#             doc = ast.get_docstring(node)
#             if doc:
#                 parts.append(doc)
#             for stmt in ast.walk(node):
#                 if isinstance(stmt, ast.Assert):
#                     parts.append(ast.unparse(stmt.test))
#                 if isinstance(stmt, ast.Call):
#                     if isinstance(stmt.func, ast.Attribute):
#                         parts.append(stmt.func.attr)
#                     elif isinstance(stmt.func, ast.Name):
#                         parts.append(stmt.func.id)
#             self.tests.append({
#                 "test_id": f"{self.file_path}::{node.name}",
#                 "text": " ".join(parts)
#             })
#         self.generic_visit(node)

# def extract_tests_from_dir(test_root):
#     test_ids, test_texts = [], []
#     for root, _, files in os.walk(test_root):
#         for file in files:
#             if file.startswith("test_") and file.endswith(".py"):
#                 path = os.path.join(root, file)
#                 with open(path, "r", encoding="utf-8") as f:
#                     tree = ast.parse(f.read())
#                 extractor = TestExtractor(path)
#                 extractor.visit(tree)
#                 for t in extractor.tests:
#                     test_ids.append(t["test_id"])
#                     test_texts.append(t["text"])
#     return test_ids, test_texts

# def generate_rtm(req_file, test_root, top_k=3, threshold=0.70):
#     req_ids,  req_texts  = read_requirements(req_file)
#     test_ids, test_texts = extract_tests_from_dir(test_root)

#     if not req_texts or not test_texts:
#         return {}

#     req_embeddings  = embed(req_texts)
#     test_embeddings = embed(test_texts)

#     similarity_matrix = cosine_similarity(req_embeddings, test_embeddings)

#     result = {}
#     for i, req_id in enumerate(req_ids):
#         sims        = similarity_matrix[i]
#         top_indices = np.argsort(sims)[::-1][:top_k]
#         matched     = [
#             {"test_id": test_ids[j], "score": round(float(sims[j]), 3)}
#             for j in top_indices if sims[j] >= threshold
#         ]
#         result[req_id] = {
#             "requirement": req_texts[i],
#             "status":      "COVERED" if matched else "NOT COVERED",
#             "tests":       matched
#         }
#     return result

import os
import ast
import re
import numpy as np
import requests
from sklearn.metrics.pairwise import cosine_similarity

# --------------------------------------------------
# CONFIG
# --------------------------------------------------

OLLAMA_URL    = "http://localhost:11434/api/embed"
EMBED_MODEL   = "bge-large"
MAX_CHARS     = 2000
SIM_THRESHOLD = 0.60
TOP_K         = 3

# --------------------------------------------------
# 1. Embedding via Ollama bge-large
# --------------------------------------------------

def embed(texts):
    embeddings = []
    for text in texts:
        text = text[:MAX_CHARS]
        response = requests.post(
            OLLAMA_URL,
            json={"model": EMBED_MODEL, "input": [text]},
            timeout=60
        )
        response.raise_for_status()
        embeddings.append(response.json()["embeddings"][0])
    return np.array(embeddings, dtype=np.float32)


# --------------------------------------------------
# 2. Read Requirements File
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
# 3. Extract Semantic Text from Test Code (AST)
# --------------------------------------------------

def _file_context(file_path):
    """
    Extract meaningful words from the file name.
    e.g. test_swinir_model.py → "swinir model"
         test_dataset_prep.py → "dataset prep"
    File name is a lightweight stable context that never dilutes embeddings.
    """
    name = os.path.basename(file_path)           # test_swinir_model.py
    name = name.replace("test_", "").replace(".py", "")  # swinir_model
    return name.replace("_", " ")                # "swinir model"


class TestExtractor(ast.NodeVisitor):
    def __init__(self, file_path):
        self.file_path   = file_path
        self.file_ctx    = _file_context(file_path)   # e.g. "swinir model"
        self.tests       = []

    def visit_FunctionDef(self, node):
        if node.name.startswith("test_"):
            parts = []

            # ── 1. File context (light, stable signal) ───────────────────
            # "swinir model" or "dataset prep" or "loss functions"
            # adds domain context without diluting the embedding
            if self.file_ctx:
                parts.append(self.file_ctx)

            # ── 2. Test function name ─────────────────────────────────────
            parts.append(node.name.replace("_", " "))

            # ── 3. Docstring ──────────────────────────────────────────────
            doc = ast.get_docstring(node)
            if doc:
                parts.append(doc)

            # ── 4. Walk the full function body ────────────────────────────
            for stmt in ast.walk(node):

                # Assert statements
                if isinstance(stmt, ast.Assert):
                    parts.append(ast.unparse(stmt.test))

                # Function/method call names + keyword args
                if isinstance(stmt, ast.Call):
                    if isinstance(stmt.func, ast.Attribute):
                        parts.append(stmt.func.attr)
                    elif isinstance(stmt.func, ast.Name):
                        parts.append(stmt.func.id)

                    for kw in stmt.keywords:
                        if kw.arg:
                            parts.append(kw.arg.replace("_", " "))

                # Numeric and string constants — filtered
                if isinstance(stmt, ast.Constant):
                    if isinstance(stmt.value, bool):
                        pass
                    elif isinstance(stmt.value, (int, float)):
                        if abs(stmt.value) > 1:
                            parts.append(str(stmt.value))
                    elif isinstance(stmt.value, str):
                        val = stmt.value.strip()
                        if len(val) > 2:
                            parts.append(val)

                # Variable names from assignments
                if isinstance(stmt, ast.Assign):
                    for target in stmt.targets:
                        if isinstance(target, ast.Name):
                            parts.append(target.id.replace("_", " "))

                # Type-annotated variable names
                if isinstance(stmt, ast.AnnAssign):
                    if isinstance(stmt.target, ast.Name):
                        parts.append(stmt.target.id.replace("_", " "))

            # ── 5. Deduplicate while preserving order ─────────────────────
            seen = set()
            unique_parts = []
            for p in parts:
                if p not in seen:
                    seen.add(p)
                    unique_parts.append(p)

            self.tests.append({
                "test_id": f"{self.file_path}::{node.name}",
                "text":    " ".join(unique_parts)
            })

        self.generic_visit(node)


# --------------------------------------------------
# 4. Walk Test Directory
# --------------------------------------------------

def extract_tests_from_dir(test_root):
    test_ids, test_texts = [], []
    for root, _, files in os.walk(test_root):
        for file in files:
            if file.startswith("test_") and file.endswith(".py"):
                path = os.path.join(root, file)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        source = f.read()
                    tree = ast.parse(source)
                    extractor = TestExtractor(path)
                    extractor.visit(tree)
                    for t in extractor.tests:
                        test_ids.append(t["test_id"])
                        test_texts.append(t["text"])
                except SyntaxError:
                    print(f"⚠️  Skipping {path} — syntax error")
    return test_ids, test_texts


# --------------------------------------------------
# 5. RTM Generation Pipeline
# --------------------------------------------------

def generate_rtm(req_file, test_root, top_k=TOP_K, threshold=SIM_THRESHOLD):
    req_ids,  req_texts  = read_requirements(req_file)
    test_ids, test_texts = extract_tests_from_dir(test_root)

    if not req_texts or not test_texts:
        return {}

    req_embeddings  = embed(req_texts)
    test_embeddings = embed(test_texts)

    similarity_matrix = cosine_similarity(req_embeddings, test_embeddings)

    result = {}
    for i, req_id in enumerate(req_ids):
        sims        = similarity_matrix[i]
        top_indices = np.argsort(sims)[::-1][:top_k]

        matched = [
            {"test_id": test_ids[j], "score": round(float(sims[j]), 3)}
            for j in top_indices if sims[j] >= threshold
        ]

        # best_match: show closest test for NOT COVERED
        # score 0.55-0.59 → test exists but name too generic
        # score < 0.50    → test genuinely doesn't exist
        best_idx   = int(np.argmax(sims))
        best_match = {
            "test_id": test_ids[best_idx],
            "score":   round(float(sims[best_idx]), 3)
        } if not matched else None

        entry = {
            "requirement": req_texts[i],
            "status":      "COVERED" if matched else "NOT COVERED",
            "tests":       matched
        }
        if best_match:
            entry["best_match"] = best_match

        result[req_id] = entry

    return result