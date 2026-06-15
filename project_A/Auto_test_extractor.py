import os
import ast

TEST_ROOT = r"/home/olj3kor/praveen/Complete_Repo/TB_Project/tests"  # change if needed


def extract_tests_from_file(file_path):
    results = []

    with open(file_path, "r", encoding="utf-8") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return results

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            test_name = node.name

            # 1️⃣ Try docstring
            docstring = ast.get_docstring(node)
            if docstring:
                description = docstring.strip().replace("\n", " ")
            else:
                description = "No description provided"

            results.append((test_name, description))

    return results


def scan_test_directory(root_dir):
    all_tests = []

    for root, _, files in os.walk(root_dir):
        for file in files:
            if file.startswith("test_") and file.endswith(".py"):
                file_path = os.path.join(root, file)
                all_tests.extend(extract_tests_from_file(file_path))

    return all_tests


if __name__ == "__main__":
    tests = scan_test_directory(TEST_ROOT)

    for name, desc in tests:
        print(f"{name} | {desc}")
