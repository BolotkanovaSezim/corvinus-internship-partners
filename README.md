# Corvinus Career Partners

**Which employers should a university approach next, and what would students want from that partnership?**

I built Corvinus Career Partners to explore these questions using job advertisements, student preferences and an AWS data pipeline.

| Student survey | Cleaned vacancy snapshot | Employer shortlist |
|:---:|:---:|:---:|
| **250 synthetic responses** | **171 records** | **34 employer names · 77 advertisements** |

*Results shown below use the 6 December 2026 vacancy snapshot and a synthetic survey created for this project.*

[View the dashboards](powerbi/PBi_Project_Dashboards.pdf) · [Open the Power BI report](powerbi/Corvinus_Career_Partners.pbix) · [Read the SQL](athena_analysis.sql)

## Contents

1. [Why I built this](#1-why-i-built-this)
2. [What the dashboards show](#2-what-the-dashboards-show)
3. [How I built the pipeline](#3-how-i-built-the-pipeline)
4. [Turning advertisements into useful data](#4-turning-advertisements-into-useful-data)
5. [How I checked the results](#5-how-i-checked-the-results)
6. [Running the pipeline again](#6-running-the-pipeline-again)
7. [Why I chose these services](#7-why-i-chose-these-services)
8. [Cost](#8-cost)
9. [What still needs work](#9-what-still-needs-work)
10. [Code and AI assistance](#10-code-and-ai-assistance)
11. [What I achieved](#11-what-i-achieved)

## 1. Why I built this

At career fairs in Hungary, I encountered employers whose opportunities were limited to Hungarian-speaking applicants. As an international student, this made me think about how universities choose employer contacts and organise career events.

I wanted to explore whether combining vacancy data with student interests could give a career centre a better starting point for those decisions.

The idea is straightforward: collect advertisements, identify the employers behind them, and compare their activity with the directions students want to pursue. The career centre can then investigate the most relevant contacts and ask about opportunities, eligibility and possible events.

| Task | What I built to support it |
|---|---|
| Find employers active in a career direction. | A filterable list built from two vacancy APIs. |
| Compare employer activity with student interests. | SQL outputs connecting advertisements and survey responses by direction. |
| Explore suitable event formats. | A dashboard showing interest in fairs, workshops, lectures and company visits. |

The main user I designed for is the university career centre’s employer relations team. Students would benefit from more relevant outreach; a university data or IT owner would maintain the pipeline.

My goal for 10 December 2026 was to demonstrate daily vacancy collection, combine it with survey data, and produce a report whose numbers I could trace back to the data and checks.

## 2. What the dashboards show

I organised the report in the order I would approach the planning task: understand student interests first, then explore employers.

### Student career interests

<img width="1800" height="1032" alt="Student career interests and event preferences" src="https://github.com/user-attachments/assets/c6a848c0-50f6-4e13-9443-9def7dba429a" />

Finance, Marketing & Sales, and IT & Data attracted **100 of the 250 responses: 40.0% of the sample**.

| Career direction | Respondents |
|---|---:|
| Finance | 36 |
| Marketing & Sales | 34 |
| IT & Data | 30 |

Career fairs were the most selected event format: **143 respondents, or 57.2%**. Guest lectures received 88 selections, workshops 86, and company visits 74. Respondents could choose several formats or none.

With a real survey, this page would help the career centre decide where to focus its first conversations. Here, the synthetic responses let me demonstrate that process without collecting personal data.

### Potential employer partners

<img width="1800" height="1032" alt="Employer shortlist and student demand by career direction" src="https://github.com/user-attachments/assets/cfd4a7d1-3d6f-4aee-b41a-fa2f3e11bc8b" />

The second page contains **34 employer names associated with 77 advertisements**. Users can filter by direction and see how each name was identified.

Finance is a useful example: **36 interested respondents, 7 employer names and 9 advertisements**. I checked this combination using the Finance filter and the exported results.

Legal & Compliance shows a different situation: **8 interested respondents and no identified employers in the sample**. That gives the career centre a reason to search more broadly in this direction.

These names are starting points for research. Before contacting an employer as a potential partner, the career centre would still need to check relevant roles, language requirements and eligibility.

An employer can appear in several directions, and student counts repeat across employer rows. Adding those rows would overstate the totals.

## 3. How I built the pipeline

```mermaid
flowchart TD
    E["EventBridge daily rule"] --> I["Lambda: ingest"]
    A["JobData + Jooble APIs"] --> I
    I --> R["S3: raw responses"]
    I --> C["Lambda: clean"]
    R --> C
    C --> S["S3: current snapshot + history"]
    C --> L["Cleaning report + CloudWatch logs"]
    S --> Q["Athena: analytical views"]
    U["S3: synthetic survey"] --> Q
    Q --> X["Manual CSV exports"]
    X --> P["Power BI report"]
```

I split the Python work into two Lambda functions so collection and cleaning could be inspected separately.

1. An EventBridge rule targets ingestion at **10:00 UTC each day**.
2. Ingestion saves eight API responses in S3, then invokes cleaning.
3. Cleaning validates required fields, removes HTML and repeated IDs, and checks that all input files belong to the same ingestion run.
4. The function writes the current dataset, a historical snapshot and a cleaning report.
5. Athena applies the classification and employer rules, then combines the results with survey aggregates.
6. I export three SQL results to CSV and refresh Power BI.

Collection and cleaning are scheduled. I run the SQL checks, exports and dashboard refresh manually.

Keeping the raw responses and historical outputs means I can investigate a result without relying only on the latest dashboard.

## 4. Turning advertisements into useful data

### Sources

| Source | What I collect | What affects the results |
|---|---|---|
| [JobData](https://jobdataapi.com/docs/) | Internship advertisements in Hungary at SAP, Bosch, Citi and Morgan Stanley; one response page per company. | Anonymous responses return at most 20 records per request. |
| [Jooble](https://jooble.org/api/about) | Two pages each for `intern` and `gyakornok` searches in Budapest. | Searches overlap and descriptions contain snippets. |
| [Synthetic survey](student_career_survey.csv) | 250 fictional responses dated November 2026, covering 13 career directions and four event formats. | Preferences were generated for the demonstration. |

The Jooble key is stored in a Lambda environment variable. The survey contains no real personal data.

### Classification and employer identification

Collecting advertisements was only the first step. I needed a consistent way to connect their wording with the survey categories.

| Step | What I did |
|---|---|
| Career level | Used English and Hungarian title terms to identify internship, student and entry-level roles. |
| Screening | Applied explicit scope rules and kept uncertain records labelled for review. |
| Career direction | Assigned one primary direction using the first matching keyword rule. |
| Employer identification | Used source-reported names or explicit client phrases in known agencies’ advertisements. |
| Survey integration | Joined by career direction and kept directions with no employer matches visible in the overview. |

Recruitment agencies needed particular attention. An agency name alone does not tell the career centre which company is hiring. For known agencies, I used explicit phrases naming the client and retained the identification basis in the output.

<details>
<summary>How I improved the classification rules</summary>

On the 2 December development sample, my first rules classified 79 of 130 candidate records. I inspected the remaining 51 and added terms such as `szoftver`, `jogász`, `test automation` and `people & organization`.

The revised rules assigned a direction to **120 of 130 candidates, or 92.3%**.

This showed that inspecting unmatched titles improved coverage. To measure accuracy, I would also need to manually label a sample and compare those labels with the SQL output.

New titles and agency wording may require further changes to the rules.

</details>

For deduplication, I use **source + API record ID**. This removes repeated search results within a source; the same vacancy can still appear through both APIs.

## 5. How I checked the results

I used three checks to answer practical questions: is the data recent, did cleaning preserve valid records, and did the survey join lose any demand?

| Check | Target | Result |
|---|---|---|
| **Freshness:** oldest collection timestamp per source. | At most **25 hours**. | **0.38 hours; PASS** for both sources on 5 December. |
| **Correctness:** unique IDs and complete required fields. | **0 duplicate IDs and 0 missing required fields.** | **173 records, 173 distinct IDs and 0 incomplete records** on 5 December. |
| **Coverage:** survey responses and directions retained. | **100% preserved.** | **250/250 responses and 13/13 directions** on 5 December. |

<details>
<summary>See the Athena check results</summary>

<img width="725" height="367" alt="Freshness check" src="https://github.com/user-attachments/assets/77ae3603-78e6-42c5-b711-1abfd224b566" />

<img width="713" height="395" alt="ID uniqueness and required-field check" src="https://github.com/user-attachments/assets/220bc41a-f18e-4dd5-8211-b0224701e21d" />

<img width="716" height="433" alt="Survey coverage check" src="https://github.com/user-attachments/assets/085f8851-1ff0-48fd-8592-9c78b682960e" />

</details>

I chose **25 hours** because collection runs daily, with one extra hour allowed for delays. The required fields are IDs, titles, texts and application URLs. For the survey, every response and direction should survive aggregation, including directions with no employers.

AWS describes the underlying concepts of [freshness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-DataFreshness.html), [completeness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Completeness.html) and [uniqueness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Uniqueness.html). I implemented the checks in Athena.

The screenshots capture the 5 December dataset. The next day’s cleaning report contained **171 accepted records and 0 rejections**; I still need to repeat the SQL checks on that newer snapshot.

## 6. Running the pipeline again

I compared two executions to check that the pipeline could process a new collection rather than depend on a single saved dataset.

| Run | Input records | Repeated IDs removed | Accepted |
|---|---:|---:|---:|
| 5 December: manual run | 238 | 65 | 173 |
| 6 December: execution at the scheduled time | 238 | 67 | 171 |

<details>
<summary>See the successful Lambda execution</summary>

<img width="959" height="482" alt="Successful manual Lambda execution on 5 December" src="https://github.com/user-attachments/assets/351fa18f-5d7f-4e52-bd88-5d46e893001e" />

</details>

On 6 December, the log recorded **eight saved responses, 238 input records, 67 repeated IDs removed and 171 accepted records**. Ingestion took approximately **8.76 seconds**, including the cleaning invocation.

Request IDs link the raw files and historical output to the same run. The execution occurred at the expected schedule time, although the log does not record what triggered it.

My next verification step is to run the simplified Python code and consolidated SQL in AWS again. The executions above were recorded before those final changes.

## 7. Why I chose these services

I chose a daily batch workflow because employer research does not need second-by-second updates.

| Service | Why I used it |
|---|---|
| AWS Lambda | Runs the short Python jobs without maintaining a server. |
| Amazon S3 | Keeps raw responses, current data, history and reports in separate prefixes. |
| Amazon EventBridge | Starts daily collection. |
| Amazon Athena | Runs SQL over the S3 files and combines the sources. |
| AWS Glue Data Catalog | Stores table metadata for Athena; I did not need a Glue ETL job. |
| Amazon CloudWatch | Lets me inspect executions and investigate failures. |
| Power BI Desktop | Provides filters, summary cards and a PDF version of the report. |

For this workload, S3 and Athena let me work with snapshots without setting up a database server. Power BI uses imported results, so viewing the report does not repeatedly query AWS.

## 8. Cost

The saved AWS Pricing Calculator estimate is **$0.42 per month**, or **$5.04 for twelve months** at the same usage.

Region: **US East (N. Virginia)**.

| Component | Estimated monthly cost |
|---|---:|
| Amazon Athena | $0.31 |
| Amazon S3 Standard | $0.01 |
| Outbound data transfer allowance | $0.09 |
| AWS Lambda | < $0.01 |
| Amazon CloudWatch | < $0.01 |
| Amazon EventBridge | $0.00 |
| AWS Glue Data Catalog | < $0.01 |
| **Total, including rounding** | **$0.42** |

[Open the saved AWS Pricing Calculator estimate](https://calculator.aws/#/estimate?id=6e4802bd1c499c32e1d1237525158a48038a4582)

<details>
<summary>What is included in this estimate?</summary>

The saved configuration contains 210 Athena queries per day, 35 monthly requests for each Lambda function, 0.1 GB of S3 storage and 1 GB of outbound transfer.

These inputs still need to be aligned with actual usage before I use the estimate for an operational budget. The CSV export also does not show the Lambda memory and duration inputs.

API fees, Power BI licensing and staff time are excluded. Keeping more historical snapshots would increase storage.

</details>

## 9. What still needs work

The prototype gave me an employer list to investigate. Using it for real university decisions would require a real survey and a review of the shortlisted employers.

| Risk | Probability | Impact | How I would address it |
|---|---|---|---|
| API failures, rate limits or changed responses. | Medium | High | Inspect saved responses and logs; add automatic retries and failure notifications. |
| Incorrect direction or employer matches. | High | High | Review a labelled sample and inspect extracted employer names before outreach. |
| Synthetic preferences or narrow sampling distort priorities. | High | High | Run a real survey and expand the vacancy sample. |
| A failed run or old export leaves the dashboard outdated. | Medium | High | Check freshness and execution logs; record export dates and refresh the report. |

There are also a few things the current data cannot answer:

- Whether an employer accepts international students or requires Hungarian.
- Whether a collected advertisement is still open, or how many people it will hire.
- Whether a direction with no matches lacks opportunities beyond this sample.

I tested the workflow in AWS Academy. Reliable operation outside an active lab session still needs testing. I have also not yet measured staff time saved, employer responses or student placements.

## 10. Code and AI assistance

| File | What it contains |
|---|---|
| [lambda_ingest.py](lambda_ingest.py) | API collection, raw storage and the cleaning invocation. |
| [lambda_clean.py](lambda_clean.py) | Validation, cleaning, deduplication, snapshots and reports. |
| [athena_analysis.sql](athena_analysis.sql) | Source tables, classification, employer extraction, joins, exports and checks. |
| [student_career_survey.csv](student_career_survey.csv) | The synthetic survey input. |
| [survey_generation_prompt.md](survey_generation_prompt.md) | The generation prompt and requested survey constraints. |
| [Power BI files](powerbi/) | The editable report and PDF export. |

I used AI to help generate the synthetic survey, suggest English and Hungarian keywords, identify employer-name phrases, and develop code and documentation.

I then used those terms in fixed SQL rules. The running pipeline does not call an AI model.

The survey prompt requested unique IDs, consistent programme languages and study years, varied preferences and no personal data. To update the report, I collect a new snapshot, run the SQL checks and exports, and refresh Power BI. The survey stays unchanged until I replace it.

## 11. What I achieved

I started with a question from my own experience at career fairs. The project now brings vacancy collection and student preferences into a report that a career centre could use to begin employer research.

| Result | Why it matters |
|---|---|
| **238 input records → 171 cleaned records** on 6 December. | Repeated source IDs are removed, with raw files and history available for investigation. |
| **34 employer names associated with 77 advertisements.** | There is a concrete list to filter, review and develop into outreach contacts. |
| **250 survey responses and 13 directions preserved.** | Student interests remain visible even where the employer sample has gaps. |
| **Two Power BI pages with checked Finance results.** | Users can move from an overall view of demand to a specific employer research task. |

The next step I would take is a pilot with the career centre: collect real preferences, verify the employer list, and measure how long it takes to prepare an outreach shortlist. That would show whether the workflow helps the people I designed it for.
