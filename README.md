# Corvinus Career Partners

**From job advertisements and student interests to a focused employer outreach list.**

An AWS data pipeline that helps a university career centre explore potential employers, compare employer activity with student interests, and plan relevant career events.

| Demonstration survey | Cleaned API snapshot | Employer research output |
|:---:|:---:|:---:|
| **250 synthetic responses** | **171 records** | **34 employer names · 77 advertisements** |

*Snapshot: 6 December 2026. Student preferences are synthetic. Employer names are research leads, not confirmed university partners.*

[View dashboard PDF](powerbi/PBi_Project_Dashboards.pdf) · [Download Power BI report](powerbi/Corvinus_Career_Partners.pbix) · [Explore SQL analysis](athena_analysis.sql)

## Contents

1. [Business problem](#1-business-problem)
2. [Dashboard insights](#2-dashboard-insights)
3. [Pipeline architecture](#3-pipeline-architecture)
4. [Data sources and transformations](#4-data-sources-and-transformations)
5. [KPIs and validation](#5-kpis-and-validation)
6. [Execution results](#6-execution-results)
7. [Design choices and cost](#7-design-choices-and-cost)
8. [Risks and limitations](#8-risks-and-limitations)
9. [Project files and AI assistance](#9-project-files-and-ai-assistance)
10. [What the project achieved](#10-what-the-project-achieved)

## 1. Business problem

At career fairs in Hungary, I encountered employers whose opportunities were limited to Hungarian-speaking applicants. This raised a practical question:

**How could a university discover more relevant employer contacts and plan career events around students’ interests?**

Employer advertisements and student preferences provide two different perspectives. Advertisements show employer activity; a survey shows what students want. Bringing them together can help a career centre prioritise its research and outreach.

| Proposed manual workflow | With this prototype |
|---|---|
| Search separate vacancy sources repeatedly. | Review a regularly collected, cleaned snapshot. |
| Build employer lists separately from student preferences. | Compare employer activity and demand by career direction. |
| Review event preferences separately. | Explore career interests and event formats in one report. |

**Primary user:** the university career centre’s employer relations team.

**Intended benefit:** a more structured starting point for employer research and event planning. Students are the intended beneficiaries; employers are potential outreach contacts.

**Project goal:** by 10 December 2026, demonstrate daily vacancy collection and a dashboard that connects potential employers with student demand, supported by freshness, data quality and coverage checks.

The prototype supports employer discovery. Language requirements and international-student eligibility still require direct verification.

## 2. Dashboard insights

The Power BI report follows two questions: **what interests students, and which employers could the career centre investigate?**

### Student career interests

<img width="1800" height="1032" alt="student-interests" src="https://github.com/user-attachments/assets/c6a848c0-50f6-4e13-9443-9def7dba429a" />


The first page summarises career directions and interest in four event formats.

| Finding | Result |
|---|---:|
| Finance | 36 respondents |
| Marketing & Sales | 34 respondents |
| IT & Data | 30 respondents |
| Top three directions combined | **100 of 250 respondents — 40.0%** |
| Career fair interest | **143 of 250 respondents — 57.2%** |

Guest lectures received 88 selections, practical workshops 86, and company visits 74. Students could select several events or none.

**Decision supported:** identify directions and event formats to explore first. These results demonstrate the workflow using synthetic preferences; they are not findings from a real Corvinus survey.

### Potential employer partners

<img width="1800" height="1032" alt="employer-discovery" src="https://github.com/user-attachments/assets/cfd4a7d1-3d6f-4aee-b41a-fa2f3e11bc8b" />


The second page presents a filterable employer research list with career directions, advertisement counts and identification basis.

| Example | Observation | Possible next action |
|---|---|---|
| Finance | 36 interested respondents, 7 employer names and 9 advertisements. | Review these employers and verify relevant opportunities. |
| Legal & Compliance | 8 interested respondents, with no identified employers in this sample. | Broaden the search before concluding that opportunities are absent. |

The Finance filter was checked against the exported results: **7 employer names, 9 advertisements and 36 interested respondents**.

Employer counts overlap across directions. Student counts repeat across employers. These values should not be summed across employer rows.

## 3. Pipeline architecture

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

1. **Collect:** an EventBridge rule targets ingestion at **10:00 UTC daily**. The ingestion function saves eight API responses and invokes cleaning.
2. **Clean:** validate required fields, remove HTML and duplicate source-prefixed IDs, and check that all eight input files belong to one ingestion run.
3. **Store:** publish the current cleaned dataset, a historical snapshot and a cleaning report.
4. **Analyse:** Athena classifies vacancies, resolves employer names and joins survey aggregates by career direction.
5. **Present:** manually export three SQL results and refresh Power BI.

**Automated:** API collection and cleaning.

**Manual:** Athena checks, CSV exports and dashboard refresh.

## 4. Data sources and transformations

| Source | Scope and access | Main limitation |
|---|---|---|
| [JobData](https://jobdataapi.com/docs/) | Public API results for internships in Hungary at SAP, Bosch, Citi and Morgan Stanley; one response page per company. | Anonymous results are capped at 20 per request; this is a selected company sample. |
| [Jooble](https://jooble.org/api/about) | API key; two pages each for `intern` and `gyakornok` searches in Budapest. | Searches overlap and descriptions are snippets. |
| [Synthetic student survey](student_career_survey.csv) | Static CSV containing 250 fictional responses, November 2026 dates, 13 directions and four event formats. | Demonstration data, not measured student demand. |

The Jooble API key is stored in a Lambda environment variable. The survey contains no real personal data.

### Transformation logic

| Step | Method | Purpose |
|---|---|---|
| Career level | English and Hungarian title keywords. | Identify internship, student and entry-level roles; retain other records for review. |
| Screening | Explicit inclusion and exclusion rules. | Separate candidate advertisements from review and outside-scope records. |
| Career direction | First matching title-keyword rule. | Assign one primary direction for comparison with the survey. |
| Employer resolution | Source-reported names or explicit client phrases in known agencies’ advertisements. | Identify potential employers while retaining the identification basis. |
| Integration | Aggregate by direction and preserve demand through a LEFT JOIN in the direction overview. | Keep directions visible even when no employers are identified. |

<details>
<summary>How the classification rules developed</summary>

Exploratory Athena queries were used to inspect unmatched advertisements.

On the 2 December development sample:

- Initial rules classified 79 of 130 candidate records.
- The remaining 51 records were inspected.
- Additional terms included `szoftver`, `jogász`, `test automation` and `people & organization`.
- Revised rules classified **120 of 130 candidates — 92.3% coverage**.

This measures classification coverage, not accuracy. It is a historical development result, separate from the final dashboard snapshot.

Keyword and employer-extraction rules may need updating when new titles, agencies or wording appear.

</details>

Deduplication uses **source + API record ID**. Matching advertisements across different APIs can therefore remain in the dataset.

## 5. KPIs and validation

Three prototype acceptance targets cover **freshness, correctness and coverage**. Each is measured through an Athena query.

| KPI | Target | Observed result |
|---|---|---|
| **Freshness:** age of the oldest collection timestamp per source. | **≤25 hours:** daily collection plus a one-hour delay allowance. | **0.38 hours; PASS** for both sources on 5 December. |
| **Correctness:** ID uniqueness and required-field completeness. | **0 duplicate IDs; 0 missing required fields.** | **173 records, 173 distinct IDs and 0 incomplete records** on 5 December. |
| **Coverage:** preservation of survey responses and directions. | **100% retained**, including directions without identified employers. | **250/250 responses and 13/13 directions** retained on 5 December. |

<details>
<summary>View KPI validation screenshots</summary>

<img width="725" height="367" alt="freshness-2026-12-05" src="https://github.com/user-attachments/assets/77ae3603-78e6-42c5-b711-1abfd224b566" />
<img width="713" height="395" alt="quality-2026-12-05" src="https://github.com/user-attachments/assets/220bc41a-f18e-4dd5-8211-b0224701e21d" />
<img width="716" height="433" alt="survey-coverage-2026-12-05" src="https://github.com/user-attachments/assets/085f8851-1ff0-48fd-8592-9c78b682960e" />

</details>

### Why these targets?

- **Freshness:** a daily collection cycle provides the 24-hour baseline; one additional hour allows for delays.
- **Correctness:** the cleaning contract requires IDs, titles, texts and application URLs.
- **Coverage:** aggregation should preserve every survey response and career direction; missing employer matches should not remove student demand.

AWS documents the concepts of [data freshness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-DataFreshness.html), [completeness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Completeness.html) and [uniqueness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Uniqueness.html). This project implements its checks in Athena.

These are dated observations, not a long-term service guarantee. Freshness measures collection age, not whether an advertisement remains open.

The 6 December cleaning report separately records **171 accepted records and 0 rejections**. The SQL checks need rerunning against that newer snapshot.

## 6. Execution results

| Execution | Input records | Duplicate IDs removed | Accepted records |
|---|---:|---:|---:|
| 5 December: manual run | 238 | 65 | 173 |
| 6 December: run at the scheduled time | 238 | 67 | 171 |

<details>
<summary>View Lambda execution evidence</summary>
<img width="959" height="482" alt="manual-run-2026-12-05" src="https://github.com/user-attachments/assets/351fa18f-5d7f-4e52-bd88-5d46e893001e" />


</details>
The 6 December log records:

- **8 API responses saved.**
- **238 input records processed.**
- **67 duplicate source-prefixed IDs removed.**
- **171 records accepted; 0 rejected.**
- **8,756.38 ms ingestion duration.**

Request IDs connect the raw files and historical output to the same ingestion run.

The execution time is consistent with the daily schedule, although the log alone does not identify the invocation trigger. Repeated processing has been demonstrated; a sustained reliability rate has not been measured.

The later code simplification and consolidated SQL still require a fresh AWS verification run.

## 7. Design choices and cost

### Why this architecture?

| Choice | Reason |
|---|---|
| AWS Lambda | Short, scheduled Python jobs without maintaining an always-running server. |
| Amazon S3 | Raw responses, current data, historical snapshots and reports in separate prefixes. |
| Amazon EventBridge | Daily collection without manual initiation. |
| Amazon Athena | SQL analysis directly over S3 files without a database server. |
| AWS Glue Data Catalog | Table metadata for Athena; no Glue ETL job is used. |
| Amazon CloudWatch | Execution logs and metrics for investigating runs. |
| Power BI Desktop | Interactive filters and a shareable PDF; refresh remains manual. |

Daily batch collection fits employer research, where second-by-second updates are unnecessary.

### Estimated AWS cost

**Saved preliminary estimate: $0.42/month · $5.04/year.**

Region: **US East (N. Virginia)**. The annual figure assumes unchanged monthly usage.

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

[View the saved AWS Pricing Calculator estimate](https://calculator.aws/#/estimate?id=6e4802bd1c499c32e1d1237525158a48038a4582)

<details>
<summary>Estimate assumptions</summary>

The saved configuration includes:

- 210 Athena queries per day.
- 35 requests per month for each Lambda function.
- 0.1 GB of S3 storage.
- 1 GB of outbound transfer.

These are calculator assumptions, not measured workload. Lambda duration and memory inputs are absent from the CSV export, so the configuration needs reconciliation before operational budgeting.

Paid API access, Power BI licensing and staff time are excluded. Retaining historical snapshots increases storage over time.

</details>

## 8. Risks and limitations

Probability and impact are qualitative prototype assessments.

| Risk | Probability | Impact | Mitigation or next step |
|---|---|---|---|
| API failures, rate limits or response changes. | Medium | High | Retain raw files and logs; investigate and rerun. Automated HTTP retries and failure alerts are future work. |
| Incorrect classification or employer extraction. | High | High | Preserve review labels and identification basis; inspect matches before outreach. |
| Synthetic demand or limited sampling leads to misleading conclusions. | High | High | Label demonstration data and validate with a real survey and broader sources. |
| Failed collection or an outdated dashboard export. | Medium | High | Check execution logs and freshness; date exports and refresh Power BI. |

### Interpretation boundaries

- Language requirements, work authorisation and international-student eligibility are not verified.
- Advertisements are not equivalent to available job places.
- A recently collected advertisement may already be closed.
- An empty category does not prove that no opportunities exist.
- Employer names are potential research contacts, not confirmed partners.
- Operation outside an active AWS Academy lab has not been established.
- Time savings, outreach conversion and student placements remain unmeasured.

## 9. Project files and AI assistance

| File | Purpose |
|---|---|
| [lambda_ingest.py](lambda_ingest.py) | Collect API responses, save raw files and invoke cleaning. |
| [lambda_clean.py](lambda_clean.py) | Validate, clean and deduplicate records; save snapshots and reports. |
| [athena_analysis.sql](athena_analysis.sql) | Define tables, analytical views, dashboard exports and KPI checks. |
| [student_career_survey.csv](student_career_survey.csv) | Synthetic demonstration input. |
| [survey_generation_prompt.md](survey_generation_prompt.md) | Survey generation prompt and requested realism constraints. |
| [Power BI files](powerbi/) | Interactive report and PDF export. |

AI assisted with survey generation, English and Hungarian classification keywords, explicit employer phrases, code and documentation.

The survey prompt requested unique IDs, programme/language consistency, varied preferences and no personal data.

**The running pipeline does not call an AI model.** It applies fixed Python validation steps and SQL rules.

To update the report: collect and clean a new snapshot, run the SQL checks and export queries, then refresh Power BI. The survey remains static unless deliberately replaced.

## 10. What the project achieved

| Measured result | What it establishes | Decision supported |
|---|---|---|
| **238 → 171 records**, with 67 repeated IDs removed on 6 December. | A traceable cleaning step with an explicit deduplication boundary. | Analyse a consistent snapshot instead of overlapping search responses. |
| **34 employer names from 77 advertisements** in the employer output. | A filterable list with identification basis. | Select employers for further research and eligibility checks. |
| **250 responses and 13 directions preserved.** | Student demand remains visible, including directions with no employer matches. | Identify where additional employer research is needed. |
| **40.0%** of responses in the top three directions; **57.2%** interested in career fairs. | Survey responses become comparable planning priorities. | Demonstrate how real preferences could inform outreach and event planning. |

The prototype connects collection, cleaning, SQL analysis and reporting into an inspectable employer-discovery workflow.

**Next step:** test it with a career centre using real student preferences, verified employers, and measured research time and outreach outcomes.
