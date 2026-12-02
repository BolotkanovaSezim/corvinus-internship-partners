import html
import json
import re
from datetime import datetime, timezone

import boto3

BUCKET = "corvinus-career-partners-sezim-2026"

FOLDERS = [
    "jobdata/sap",
    "jobdata/bosch",
    "jobdata/citi",
    "jobdata/morgan-stanley",
    "jooble/intern/page_1",
    "jooble/intern/page_2",
    "jooble/gyakornok/page_1",
    "jooble/gyakornok/page_2",
]

s3 = boto3.client("s3")


# Find and read the latest saved response.
def read_latest(folder):
    latest = None
    paginator = s3.get_paginator("list_objects_v2")

    for page in paginator.paginate(
        Bucket=BUCKET, Prefix=f"raw/{folder}/"
    ):
        for file in page.get("Contents", []):
            if file["Key"].endswith(".json"):
                if latest is None:
                    latest = file
                elif file["LastModified"] > latest["LastModified"]:
                    latest = file

    if latest is None:
        raise ValueError(f"No source file: {folder}")

    key = latest["Key"]
    response = s3.get_object(Bucket=BUCKET, Key=key)
    data = json.loads(response["Body"].read())
    fetched_at = response.get("Metadata", {}).get("fetched_at")

    if not isinstance(data, dict) or not fetched_at:
        raise ValueError(f"Invalid source file: {key}")

    return data, key, fetched_at


def lambda_handler(event, context):
    rows = []
    rejected = []
    sources = []
    seen_ids = set()
    run_ids = set()
    input_count = 0
    duplicate_count = 0

    for folder in FOLDERS:
        data, key, fetched_at = read_latest(folder)
        source = folder.split("/")[0]
        run_ids.add(key.split("/")[-1])

        # The APIs use different names for similar fields.
        if source == "jobdata":
            jobs = data.get("results")
            total = data.get("count")
        else:
            jobs = data.get("jobs")
            total = data.get("totalCount")

        if not isinstance(jobs, list) or type(total) is not int:
            raise ValueError(f"Invalid response structure: {key}")

        if total < len(jobs):
            raise ValueError(f"Invalid record count: {key}")

        input_count += len(jobs)
        sources.append({
            "source_key": key,
            "received": len(jobs),
            "matching": total,
        })

        for job in jobs:
            if not isinstance(job, dict):
                raise ValueError(f"Invalid record structure: {key}")

            if source == "jobdata":
                company = job.get("company") or {}
                advertiser = company.get("name") or ""
                text = job.get("description")
                url = job.get("application_url")
                text_type = "full_description"
            else:
                advertiser = job.get("company") or ""
                text = job.get("snippet")
                url = job.get("link")
                text_type = "snippet"

            job_id = job.get("id")
            title = job.get("title")

            valid = type(job_id) is int

            for value in [title, text, url]:
                if not isinstance(value, str) or not value.strip():
                    valid = False

            if not valid:
                rejected.append({
                    "source_key": key,
                    "job_id": job_id,
                    "reason": "Invalid ID or missing title, text or URL",
                })
                continue

            # Remove HTML and extra spaces.
            text = re.sub(r"<[^>]+>", " ", text)
            text = html.unescape(text)
            text = re.sub(r"\s+", " ", text).strip()

            if not text:
                rejected.append({
                    "source_key": key,
                    "job_id": job_id,
                    "reason": "Empty text after cleaning",
                })
                continue

            record_id = f"{source}:{job_id}"

            if record_id in seen_ids:
                duplicate_count += 1
                continue

            seen_ids.add(record_id)

            if advertiser == "Bosch Group":
                advertiser = "Bosch"

            rows.append({
                "record_id": record_id,
                "source": source,
                "title": title.strip(),
                "advertiser": advertiser,
                "location": job.get("location") or "",
                "description_text": text,
                "text_type": text_type,
                "application_url": url.strip(),
                "source_fetched_at": fetched_at,
                "source_key": key,
                "response_incomplete": total > len(jobs),
            })

    # Stop before saving if files come from different runs.
    if len(run_ids) != 1:
        raise ValueError("Source files belong to different ingestion runs")

    lines = []

    for row in rows:
        lines.append(json.dumps(row, ensure_ascii=False))

    body = "\n".join(lines).encode("utf-8")

    # Use the first source file to identify the ingestion snapshot.
    first_key = sources[0]["source_key"]
    date_folder = first_key.split("/")[-2]
    ingestion_id = first_key.split("/")[-1].removesuffix(".json")

    history_key = (
        f"cleaned/vacancies/history/{date_folder}/"
        f"{ingestion_id}/vacancies.jsonl"
    )

    output_key = "cleaned/vacancies/current/vacancies.jsonl"

    # Save history first. Reprocessing the same run uses the same key.
    s3.put_object(
        Bucket=BUCKET,
        Key=history_key,
        Body=body,
        ContentType="application/x-ndjson",
    )

    # Replace the current snapshot only after history was saved.
    s3.put_object(
        Bucket=BUCKET,
        Key=output_key,
        Body=body,
        ContentType="application/x-ndjson",
    )

    report = {
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "ingestion_id": ingestion_id,
        "input_records": input_count,
        "accepted_records": len(rows),
        "rejected_records": len(rejected),
        "duplicate_records": duplicate_count,
        "output_key": output_key,
        "history_key": history_key,
        "sources": sources,
        "rejections": rejected,
    }

    s3.put_object(
        Bucket=BUCKET,
        Key=f"reports/cleaning/{context.aws_request_id}.json",
        Body=json.dumps(report, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )

    print(json.dumps(report))
    return report