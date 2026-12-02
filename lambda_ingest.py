import json
from datetime import datetime, timezone
from urllib.request import urlopen

import boto3

BUCKET = "corvinus-career-partners-sezim-2026"
URL = (
    "https://jobdataapi.com/api/jobs/"
    "?country_code=HU&company_name=SAP&type_id=4"
)

s3 = boto3.client("s3")


def lambda_handler(event, context):
    fetched_at = datetime.now(timezone.utc)

    # Fetch one response from the external API.
    with urlopen(URL, timeout=45) as response:
        raw_body = response.read()
        http_status = response.status

    # Check the response structure before saving.
    data = json.loads(raw_body)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    jobs = data.get("results")
    total = data.get("count")

    if not isinstance(jobs, list) or not isinstance(total, int):
        raise ValueError("Missing or invalid results/count")

    # Keep each response as a separate raw snapshot.
    date = fetched_at.strftime("%Y-%m-%d")
    key = (
        f"raw/jobdata/sap/fetch_date={date}/"
        f"{context.aws_request_id}.json"
    )

    s3.put_object(
        Bucket=BUCKET,
        Key=key,
        Body=raw_body,
        ContentType="application/json",
        Metadata={
            "fetched_at": fetched_at.isoformat(),
            "source": "jobdataapi",
        },
    )

    summary = {
        "http_status": http_status,
        "matching_records": total,
        "received_records": len(jobs),
        "truncated": total > len(jobs),
        "fetched_at": fetched_at.isoformat(),
        "s3_key": key,
    }
    print(json.dumps(summary))
    return summary