import requests
import json
import config

def deliver_report(report_json):
    try:
        response = requests.post(
            config.N8N_WEBHOOK_URL,
            json=report_json,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        if response.status_code != 200:
            print(f"WARNING: n8n delivery failed with status {response.status_code}: {response.text}")
    except Exception as e:
        print(f"ERROR: n8n delivery failed: {e}")
