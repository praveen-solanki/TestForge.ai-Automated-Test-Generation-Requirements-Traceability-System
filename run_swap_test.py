import requests
import time
import os
import sys

sys.path.append('unified_kg')
os.environ["NO_PROXY"] = "*"
BASE = "http://localhost:9555/api"

def get_node_count():
    try:
        from neo4j_driver import driver
        res = driver.run_query("MATCH (n) RETURN count(n) as c")
        return res[0]['c']
    except Exception as e:
        return -1

print("--- Project Swap Test ---")
requests.post("http://localhost:9555/api/analyze_github", json={
    "project_name": "baseline",
    "github_url": "https://github.com/pypa/sampleproject"
})
time.sleep(20) 
initial = get_node_count()
print(f"Initial (Project 1) nodes: {initial}")

print("\nStarting Project 2 (Triggering WIPE)")
res = requests.post(f"{BASE}/analyze_github", json={
    "project_name": "swapped",
    "github_url": "https://github.com/requests/requests"
})

if res.status_code == 400:
    print("Blocked by concurrency (Good!) - waiting for first to finish...")
    while True:
        time.sleep(10)
        status = requests.get(f"{BASE}/pipeline_status").json()
        if not status.get("running"): break
    
    print("Project 1 finished. Starting Project 2 again...")
    requests.post(f"{BASE}/analyze_github", json={
        "project_name": "swapped",
        "github_url": "https://github.com/requests/requests"
    })

# Now it should wipe
time.sleep(5) 
final = get_node_count()
print(f"Nodes during/after swap: {final}")

if final < initial:
    print("\nSUCCESS: Database wipe detected correctly.")
else:
    print("\nFAILURE: Node count did not drop.")
