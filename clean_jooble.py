import csv
import html
import json
import re
from collections import Counter
from pathlib import Path

INPUT_FOLDER = Path("data/raw/jooble/20261202T202604Z")
OUTPUT_FOLDER = Path("data/checked/jooble_v2")
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

FILE_NAMES = [
    "intern_page_1.json",
    "intern_page_2.json",
    "gyakornok_page_1.json",
    "gyakornok_page_2.json",
]

# Preliminary direction rules based on job titles.
DIRECTION_RULES = {
    "IT and data": (
        r"\bit\b|software|szoftver|developer|fejlesztő|"
        r"data|adat|business analyst|technical analyst|helpdesk"
    ),
    "Finance": (
        r"financ|pénzügy|account|könyvel|számvit|"
        r"bankár|banking|settlement|hitel|jelzálog"
    ),
    "HR": r"\bhr\b|recruit|toborz|people.*organization|sourcing",
    "Marketing": r"marketing|social media|communications|kommunikáció",
    "Logistics": r"logistic|logisztik|beszerz|procurement|supply",
    "Engineering": r"mérnök|technikus|építés|épületgépész|system ip",
    "Law": r"jogász|legal|policy research",
}

jobs = []
seen_ids = set()
input_count = 0
duplicate_count = 0

# 1. Read saved responses and remove repeated Jooble IDs.
for file_name in FILE_NAMES:
    with open(INPUT_FOLDER / file_name, encoding="utf-8") as file:
        data = json.load(file)

    for job in data["jobs"]:
        input_count += 1
        job_id = str(job["id"])

        if job_id in seen_ids:
            duplicate_count += 1
            continue

        seen_ids.add(job_id)
        job["raw_file"] = file_name
        jobs.append(job)

output_rows = []

# 2. Clean and classify each record.
for job in jobs:
    title = html.unescape(job["title"]).strip()
    title_lower = title.casefold()

    snippet = re.sub(r"<[^>]+>", " ", job["snippet"])
    snippet = html.unescape(snippet)
    snippet = re.sub(r"\s+", " ", snippet).strip()

    advertiser = job.get("company") or ""
    advertiser = re.sub(r"\s+", " ", advertiser).strip()

    notes = []

    # Identify the career level from the title.
    if re.search(
        r"\bintern\b|internship|gyakornok|trainee|szakmai gyakorlat",
        title,
        re.I,
    ):
        career_level = "internship_or_trainee"

    elif re.search(r"\bjunior\b|\bjr\b|\bgraduate\b", title, re.I):
        career_level = "junior_or_graduate"

    elif re.search(r"diákmunka|student position", title, re.I):
        career_level = "student_job"

    else:
        career_level = "unknown"
        notes.append("Career level unclear from title")

    # Identify possible professional directions.
    directions = []

    for direction, pattern in DIRECTION_RULES.items():
        if re.search(pattern, title, re.I):
            directions.append(direction)

    # Development does not always mean software development.
    if "business developer" in title_lower:
        directions = ["Business development"]

    if "beszállítás fejlesztő" in title_lower:
        directions = ["Logistics"]

    if not directions:
        direction_text = "unknown"
        notes.append("Direction unclear from title")
    else:
        direction_text = "; ".join(directions)

        if len(directions) > 1:
            notes.append("Multiple directions: check classification")

    # Flag specific roles outside the proposed project scope.
    outside_scope = False

    if re.search(r"nyugdíjas.*takarító", title, re.I):
        outside_scope = True
        notes.append("Retirement-specific cleaning role")

    elif re.search(
        r"éttermi munkatárs|műszakvezető|gyorséttermi",
        title,
        re.I,
    ):
        if career_level != "internship_or_trainee":
            outside_scope = True
            notes.append("Restaurant operational role")

    # Preserve missing information and conditions needing review.
    if not advertiser:
        notes.append("Advertiser missing")

    location_review = False

    if "szakmai gyakorlat" in title_lower:
        if "vármegye" in title_lower:
            location_review = True
            notes.append("Regional title: check actual workplace")

    payment_review = False

    if re.search(r"without payment|\bunpaid\b", snippet, re.I):
        payment_review = True
        notes.append("Unpaid period mentioned: check conditions")

    # Candidate means preliminary selection, not confirmed eligibility.
    if outside_scope:
        status = "outside_scope"
    elif career_level == "unknown" or direction_text == "unknown":
        status = "review"
    else:
        status = "candidate"

    output_rows.append({
        "source": "jooble",
        "job_id": str(job["id"]),
        "title": title,
        "advertiser_original": advertiser,
        "advertiser_normalized": advertiser.casefold(),
        "career_level": career_level,
        "direction": direction_text,
        "status": status,
        "location": job.get("location") or "",
        "location_review": location_review,
        "payment_review": payment_review,
        "snippet_clean": snippet,
        "employment_type": job.get("type") or "",
        "salary": job.get("salary") or "",
        "updated": job.get("updated") or "",
        "link": job.get("link") or "",
        "raw_file": job["raw_file"],
        "source_run": INPUT_FOLDER.name,
        "review_notes": "; ".join(notes),
    })

# 3. Check that no unique records were lost.
if len(output_rows) != len(unique_jobs := seen_ids):
    raise ValueError("Output record count does not match unique IDs")

# 4. Save all classified records.
output_path = OUTPUT_FOLDER / "classified_jobs.csv"

with open(output_path, "w", encoding="utf-8-sig", newline="") as file:
    if output_rows:
        writer = csv.DictWriter(file, fieldnames=output_rows[0].keys())
        writer.writeheader()
        writer.writerows(output_rows)

# 5. Print the results.
print("Input records:", input_count)
print("Repeated IDs removed:", duplicate_count)
print("Unique records saved:", len(output_rows))

print("\n--- CAREER LEVELS ---")
levels = Counter()

for row in output_rows:
    levels[row["career_level"]] += 1

for level, count in levels.items():
    print(level, ":", count)

print("\n--- STATUS ---")
statuses = Counter()

for row in output_rows:
    statuses[row["status"]] += 1

for status, count in statuses.items():
    print(status, ":", count)

print("\n--- CORRECTED CLASSIFICATIONS ---")

for row in output_rows:
    title_lower = row["title"].casefold()

    if (
        "business developer" in title_lower
        or "beszállítás fejlesztő" in title_lower
    ):
        print(row["title"], "->", row["direction"])

print("\nSaved:", output_path.resolve())