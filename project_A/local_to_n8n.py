# import requests

# url = "http://localhost:5678/webhook-test/p"
# payload = {
#     "run_id": 123,
#     "accuracy": 0.91,
#     "prediction": "PASS"
# }

# r = requests.post(url, json=payload)
# print(r.status_code, r.text)



# import requests

# url = "http://localhost:3000/webhook-test/from-local"

# files = {
#     "file": open("requirement_doc.txt", "rb")
# }

# r = requests.post(url, files=files)
# print(r.status_code, r.text)



# import requests

# url = "http://localhost:3000/webhook-test/p"

# files = {
#     "file": ("/home/olj3kor/praveen/combo.json", open("/home/olj3kor/praveen/combo.json", "rb"), "text/plain")
# }

# r = requests.post(url, files=files)
# print(r.status_code, r.text)


import requests

url = "http://localhost:5678/webhook-test/local_n8n"

file_path = "/home/olj3kor/praveen/combo.json"

with open(file_path, "rb") as f:
    files = {
        "file": ("combo.json", f, "application/json")
    }

    response = requests.post(url, files=files)

print("Status:", response.status_code)
print("Response:", response.text)