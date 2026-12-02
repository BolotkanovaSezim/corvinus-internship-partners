import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# Enter the key at runtime. It is not saved in the files.
api_key = input("Paste your Hungarian Jooble API key: ").strip()

if not api_key:
    raise ValueError("API key is empty")

url = "https://hu.jooble.org/api/" + api_key

# Store each test run in a separate folder.
run_time = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
output_folder = Path("data/raw/jooble") / run_time
output_folder.mkdir(parents=True, exist_ok=True)

all_jobs = []
successful_requests = 0

# Fetch two pages for each search term.
for keyword in ["intern", "gyakornok"]:
    for page in [1, 2]:
        search = {
            "keywords": keyword,
            "location": "Budapest",
            "radius": "0",
            "page": page,
            "ResultOnPage": 50,
            "companysearch": False,
        }

        request = Request(
            url,
            data=json.dumps(search).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=45) as response:
                data = json.load(response)

        except HTTPError as error:
            print("Request failed. HTTP status:", error.code)
            raise SystemExit("Stopped. Do not retry repeatedly.")

        except URLError:
            raise SystemExit("Connection failed. Stopped.")

        # Save the response before cleaning.
        file_path = output_folder / f"{keyword}_page_{page}.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

        if not isinstance(data, dict):
            raise SystemExit("Unexpected response: expected a JSON object.")

        jobs = data.get("jobs")

        if not isinstance(jobs, list):
            raise SystemExit("Unexpected response: jobs list is missing.")

        successful_requests += 1
        all_jobs.extend(jobs)

        print(
            "Keyword:", keyword,
            "| Page:", page,
            "| Reported matches:", data.get("totalCount"),
            "| Received:", len(jobs),
        )

        print("Saved:", file_path)

        if len(jobs) == 0:
            break

# Remove repeated IDs across pages and searches.
unique_jobs = []
seen_ids = set()
missing_ids = 0

for job in all_jobs:
    job_id = job.get("id")

    if job_id is None:
        missing_ids += 1
        continue

    job_id = str(job_id)

    if job_id not in seen_ids:
        seen_ids.add(job_id)
        unique_jobs.append(job)

print("\n--- DATA CHECK ---")
print("Successful requests:", successful_requests)
print("Received records:", len(all_jobs))
print("Unique job IDs:", len(unique_jobs))
print("Records without ID:", missing_ids)

companies = Counter()
locations = Counter()
missing_descriptions = 0
description_lengths = []
title_matches = 0

for job in unique_jobs:
    company = job.get("company") or "Not specified"
    location = job.get("location") or "Not specified"

    companies[company] += 1
    locations[location] += 1

    snippet = job.get("snippet") or ""
    description_lengths.append(len(snippet))

    if not snippet.strip():
        missing_descriptions += 1

    title = job.get("title") or ""

    if re.search(r"\bintern\b|internship|gyakornok|trainee", title, re.I):
        title_matches += 1

print("Distinct company names:", len(companies))
print("Titles containing internship terms:", title_matches)
print("Missing snippets:", missing_descriptions)

if description_lengths:
    average = sum(description_lengths) / len(description_lengths)
    print("Average snippet length:", round(average), "characters")

print("\n--- MOST FREQUENT COMPANY NAMES ---")
for company, count in companies.most_common(20):
    print(company, ":", count)

print("\n--- MOST FREQUENT LOCATIONS ---")
for location, count in locations.most_common(10):
    print(location, ":", count)

print("\n--- FIRST FIVE EXAMPLES ---")
for job in unique_jobs[:5]:
    print("\nCompany:", job.get("company"))
    print("Title:", job.get("title"))
    print("Location:", job.get("location"))
    print("Updated:", job.get("updated"))
    print("Snippet:", job.get("snippet"))

print("\nFiles saved in:", output_folder.resolve())