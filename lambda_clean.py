import json
import re
import html
from datetime import datetime, timezone

import boto3

BUCKET = "corvinus-career-partners-sezim-2026"

COMPANIES = {
    "sap": "SAP",
    "bosch": "Bosch",
    "citi": "Citi",
    "morgan-stanley": "Morgan Stanley",
}

s3 = boto3.client("s3")


def lambda_handler(event, context):
    cleaned_jobs = []
    rejected_jobs = []
    source_summary = []
    seen_ids = set()

    input_count = 0
    duplicate_count = 0

    # 1. Find the latest file for each company.
    for company_folder, company_name in COMPANIES.items():
        prefix = f"raw/jobdata/{company_folder}/"
        latest_file = None

        paginator = s3.get_paginator("list_objects_v2")

        for page in paginator.paginate(Bucket=BUCKET, Prefix=prefix):
            for file in page.get("Contents", []):
                if not file["Key"].endswith(".json"):
                    continue

                if latest_file is None:
                    latest_file = file
                elif file["LastModified"] > latest_file["LastModified"]:
                    latest_file = file

        if latest_file is None:
            raise ValueError(f"No source file for {company_name}")

        # 2. Read the selected JSON file from S3.
        source_key = latest_file["Key"]
        response = s3.get_object(Bucket=BUCKET, Key=source_key)
        data = json.loads(response["Body"].read())

        fetched_at = response.get("Metadata", {}).get("fetched_at")

        if not isinstance(data, dict):
            raise ValueError("Source must be a JSON object")

        jobs = data.get("results")
        total = data.get("count")

        if not isinstance(jobs, list):
            raise ValueError("Source results must be a list")

        if type(total) is not int or total < len(jobs):
            raise ValueError("Invalid source count")

        if not fetched_at:
            raise ValueError("Source has no retrieval timestamp")

        truncated = total > len(jobs)
        input_count += len(jobs)

        source_summary.append({
            "company": company_name,
            "received": len(jobs),
            "matching": total,
            "truncated": truncated,
            "fetched_at": fetched_at,
            "source_key": source_key,
        })

        # 3. Check and clean each job.
        for job in jobs:
            if not isinstance(job, dict):
                rejected_jobs.append({
                    "source_key": source_key,
                    "reason": "Record is not a JSON object",
                })
                continue

            job_id = job.get("id")
            title = job.get("title")
            description = job.get("description")
            url = job.get("application_url")
            original_company = job.get("company") or {}
            original_name = original_company.get("name")

            reason = ""

            if type(job_id) is not int or job_id <= 0:
                reason = "Invalid job ID"

            for value in [title, description, url]:
                if not isinstance(value, str) or not value.strip():
                    reason = "Missing title, description or URL"

            # Accept only the expected company names.
            allowed_names = [company_name]
            if company_name == "Bosch":
                allowed_names.append("Bosch Group")

            if original_name not in allowed_names:
                reason = "Unexpected company"

            # Check the country code.
            in_hungary = False
            for country in job.get("countries") or []:
                if country.get("code") == "HU":
                    in_hungary = True

            if not in_hungary:
                reason = "Hungary not listed"

            if reason:
                rejected_jobs.append({
                    "job_id": job_id,
                    "source_key": source_key,
                    "reason": reason,
                })
                continue

            # Remove HTML tags, decode entities and tidy spaces.
            text = re.sub(r"<[^>]+>", " ", description)
            text = html.unescape(text)
            text = re.sub(r"\s+", " ", text).strip()

            if not text:
                rejected_jobs.append({
                    "job_id": job_id,
                    "source_key": source_key,
                    "reason": "Empty description after cleaning",
                })
                continue

            # Keep each API job ID only once.
            if job_id in seen_ids:
                duplicate_count += 1
                continue

            seen_ids.add(job_id)

            review_required = False
            if re.search(r"full[\s-]*time analyst", title, re.I):
                review_required = True

            cleaned_jobs.append({
                "job_id": job_id,
                "company": company_name,
                "company_original": original_name,
                "title": title.strip(),
                "location": job.get("location"),
                "description_text": text,
                "posting_language": job.get("language"),
                "published_at": job.get("published"),
                "application_url": url.strip(),
                "review_required": review_required,
                "source_truncated": truncated,
                "source_fetched_at": fetched_at,
                "source_key": source_key,
            })

    # 4. Save the current cleaned table as JSON Lines.
    lines = []

    for job in cleaned_jobs:
        lines.append(json.dumps(job, ensure_ascii=False))

    output_text = "\n".join(lines)
    output_key = "cleaned/vacancies/current/vacancies.jsonl"

    s3.put_object(
        Bucket=BUCKET,
        Key=output_key,
        Body=output_text.encode("utf-8"),
        ContentType="application/x-ndjson",
    )

    # 5. Save a separate report for this cleaning run.
    report = {
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "input_records": input_count,
        "accepted_records": len(cleaned_jobs),
        "rejected_records": len(rejected_jobs),
        "duplicate_records": duplicate_count,
        "output_key": output_key,
        "sources": source_summary,
        "rejections": rejected_jobs,
    }

    report_key = f"reports/cleaning/{context.aws_request_id}.json"

    s3.put_object(
        Bucket=BUCKET,
        Key=report_key,
        Body=json.dumps(report, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )

    print(json.dumps(report))
    return report