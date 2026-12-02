import json
import os
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import boto3

BUCKET = "corvinus-career-partners-sezim-2026"

COMPANIES = {
    "sap": "SAP",
    "bosch": "Bosch",
    "citi": "Citi",
    "morgan-stanley": "Morgan Stanley",
}

s3 = boto3.client("s3")
lambda_client = boto3.client("lambda")


# Both APIs use this function to save their responses.
def save_response(request, source, folder, run_id):
    fetched_at = datetime.now(timezone.utc)

    with urlopen(request, timeout=45) as response:
        raw_body = response.read()

    data = json.loads(raw_body)

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    if source == "jobdata":
        records = data.get("results")
        total = data.get("count")
    else:
        records = data.get("jobs")
        total = data.get("totalCount")

    if not isinstance(records, list):
        raise ValueError("Missing records list")

    if type(total) is not int or total < len(records):
        raise ValueError("Invalid record count")

    date = fetched_at.strftime("%Y-%m-%d")
    key = f"raw/{source}/{folder}/fetch_date={date}/{run_id}.json"

    s3.put_object(
        Bucket=BUCKET,
        Key=key,
        Body=raw_body,
        ContentType="application/json",
        Metadata={
            "fetched_at": fetched_at.isoformat(),
            "source": source,
        },
    )

    result = {
        "source": source,
        "query": folder,
        "received_records": len(records),
        "matching_records": total,
        "fetched_at": fetched_at.isoformat(),
        "s3_key": key,
    }

    print(json.dumps(result))
    return result


def lambda_handler(event, context):
    # Keep the permission test available.
    if event.get("check_permission"):
        response = lambda_client.invoke(
            FunctionName="career-partners-clean",
            InvocationType="DryRun",
        )
        return {"permission_check_status": response["StatusCode"]}

    api_key = os.environ.get("JOOBLE_API_KEY", "").strip()

    if not api_key:
        raise ValueError("JOOBLE_API_KEY is missing")

    results = []
    run_id = context.aws_request_id

    # 1. Fetch full descriptions from JobData.
    for company_folder, company_name in COMPANIES.items():
        parameters = urlencode({
            "country_code": "HU",
            "company_name": company_name,
            "type_id": 4,
        })

        url = "https://jobdataapi.com/api/jobs/?" + parameters
        request = Request(url)

        try:
            result = save_response(
                request, "jobdata", company_folder, run_id
            )
            results.append(result)

        except Exception as error:
            # Do not log request URLs or API keys.
            print("JobData failed:", company_name, type(error).__name__)
            raise RuntimeError("JobData request failed") from None

    # 2. Fetch broader search results from Jooble.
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
                "https://hu.jooble.org/api/" + api_key,
                data=json.dumps(search).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            try:
                result = save_response(
                    request,
                    "jooble",
                    f"{keyword}/page_{page}",
                    run_id,
                )
                results.append(result)

            except Exception as error:
                print("Jooble failed:", keyword, page, type(error).__name__)
                raise RuntimeError("Jooble request failed") from None

            if result["received_records"] == 0:
                break

    # 3. Run the existing JobData cleaning function.
    response = lambda_client.invoke(
        FunctionName="career-partners-clean",
        InvocationType="RequestResponse",
        Payload=json.dumps({}).encode("utf-8"),
    )

    cleaning_result = json.loads(response["Payload"].read())

    if response.get("FunctionError"):
        raise RuntimeError("JobData cleaning failed")

    summary = {
        "status": "complete",
        "saved_responses": len(results),
        "results": results,
        "jobdata_cleaning_result": cleaning_result,
        "jooble_cleaning_status": "not_connected_yet",
    }

    print(json.dumps(summary))
    return summary