import json
from urllib.request import urlopen

url = "https://jobdataapi.com/api/jobs/?country_code=HU&company_name=SAP&type_id=4"

with urlopen(url, timeout=45) as response:
    print("HTTP status:", response.status)
    data = json.load(response)

print("Matching records:", data["count"])
print("Received records:", len(data["results"]))

for job in data["results"]:
    print(job["company"]["name"], "-", job["title"])