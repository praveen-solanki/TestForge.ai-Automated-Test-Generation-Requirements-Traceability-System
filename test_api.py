import requests
import json
import os

os.environ["NO_PROXY"] = "*"

BASE = "http://localhost:9555/api"
endpoints = [
    ("/health", "GET", None),
    ("/metrics", "GET", None),
    ("/ghosts?limit=5", "GET", None),
    ("/impact", "POST", {"function_name": "parse_pipeline", "max_hops": 2})
]

with open("api_test_log.txt", "w") as f:
    for path, method, body in endpoints:
        f.write(f"--- {method} {path} ---\n")
        try:
            if method == "GET":
                res = requests.get(BASE + path, timeout=30)
            else:
                res = requests.post(BASE + path, json=body, timeout=30)
            f.write(json.dumps(res.json(), indent=2) + "\n\n")
        except Exception as e:
            f.write(f"ERROR: {e}\n\n")
