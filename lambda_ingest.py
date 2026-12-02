import json
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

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
    results = []

    for company_key, company_name in COMPANIES.items():
        fetched_at = datetime.now(timezone.utc)

        params = urlencode({
            "country_code": "HU",
            "company_name": company_name,
            "type_id": 4,
        })
        url = f"https://jobdataapi.com/api/jobs/?{params}"

        try:
            with urlopen(url, timeout=45) as response:
                raw_body = response.read()
                http_status = response.status

            data = json.loads(raw_body)
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")

            jobs = data.get("results")
            total = data.get("count")

            if not isinstance(jobs, list) or not isinstance(total, int):
                raise ValueError("Missing or invalid results/count")

            date = fetched_at.strftime("%Y-%m-%d")
            key = (
                f"raw/jobdata/{company_key}/fetch_date={date}/"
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
                    "company_query": company_name,
                },
            )

            result = {
                "company": company_name,
                "status": "saved",
                "http_status": http_status,
                "matching_records": total,
                "received_records": len(jobs),
                "truncated": total > len(jobs),
                "fetched_at": fetched_at.isoformat(),
                "s3_key": key,
            }

        except Exception as error:
            result = {
                "company": company_name,
                "status": "failed",
                "error_type": type(error).__name__,
                "error": str(error),
                "fetched_at": fetched_at.isoformat(),
            }

        print(json.dumps(result))
        results.append(result)

    saved = sum(r["status"] == "saved" for r in results)

    summary = {
        "status": "complete" if saved == len(COMPANIES) else "incomplete",
        "companies_saved": saved,
        "companies_failed": len(COMPANIES) - saved,
        "results": results,
    }

    print(json.dumps(summary))
    return summary