# Corvinus Career Partners

An AWS data pipeline that combines job advertisements with synthetic
student survey data to support employer partnership planning.

## Business problem

As an international student attending career fairs in Hungary,
I encountered employers whose opportunities were limited to
Hungarian-speaking applicants. This motivated me to explore how
a university career centre could plan more relevant employer contacts
and career events.

The prototype helps the career centre explore potential employers
by career direction and compare the findings with student interests.
It does not verify whether a vacancy accepts international students.

## What the project delivers

- Daily scheduled collection from JobData and Jooble.
- Cleaned vacancy data with validation, deduplication and history.
- SQL rules for career levels, directions and employer identification.
- Integration with a synthetic survey of 250 students.
- Two Power BI report pages:
  - Student career interests and event preferences.
  - Potential employers, advertisements and demand by direction.

Student preferences are synthetic. Employer names are potential
research contacts, not confirmed university partners.

## Architecture

```mermaid
flowchart TD
    E[EventBridge: daily schedule] --> I[Lambda: ingest]
    A[JobData and Jooble APIs] --> I
    I --> R[S3: raw API responses]
    I --> C[Lambda: clean]
    R --> C
    C --> S[S3: cleaned data and history]
    S --> Q[Athena: SQL analysis]
    U[S3: synthetic student survey] --> Q
    Q --> X[Manual CSV exports]
    X --> P[Power BI dashboards]
```

EventBridge starts ingestion daily at 10:00 UTC
(11:00 in Budapest during winter). After saving the API responses,
the ingestion function invokes the cleaning function.

Cleaning validates required fields, removes HTML and duplicate
source-prefixed IDs, and saves both a current snapshot and history.
Files from different ingestion runs are rejected before publishing
the cleaned snapshot.

Athena reads the S3 files and applies the SQL rules.
Dashboard data is exported to CSV and imported into Power BI manually.
The Power BI report does not refresh automatically from AWS.

## Main files

| File | Purpose |
|---|---|
| `lambda_ingest.py` | Collect API responses, save raw data and invoke cleaning. |
| `lambda_clean.py` | Validate, clean and deduplicate records; save snapshots and reports. |
| `athena_analysis.sql` | Define source tables, classification rules, survey joins, exports and checks. |
| `powerbi/Corvinus_Career_Partners.pbix` | Interactive Power BI report. |
| `powerbi/PBi_Project_Dashboards.pdf` | Exported report for viewing without Power BI. |

## Why these services?

| Service | Reason for using it |
|---|---|
| Amazon S3 | Stores raw responses, cleaned snapshots, history and reports without a database server. |
| AWS Lambda | Runs the Python ingestion and cleaning functions without maintaining a server. |
| Amazon EventBridge | Starts ingestion on a daily schedule. |
| Amazon Athena | Queries files in S3 and combines vacancy data with survey data using SQL. |
| Amazon CloudWatch | Provides execution logs and metrics for investigating failed runs. |
| Power BI Desktop | Presents the exported results through charts, tables and filters. |

## Data sources

| Source | Data collected | Main limitation |
|---|---|---|
| JobData | Internship advertisements in Hungary for SAP, Bosch, Citi and Morgan Stanley. | A selected company sample; only the returned response page is collected. |
| Jooble | Two pages each for “intern” and “gyakornok” searches in Budapest. | Search results may overlap and descriptions are short snippets. |
| Synthetic student survey | 250 responses covering 13 career directions and four event formats. | Generated demonstration data, not an actual Corvinus survey. |

Advertisements are not equivalent to available job places.
Different APIs may contain the same underlying vacancy.
A recently collected advertisement is not necessarily still open.

## Results

The following results refer to the 6 December 2026 snapshot.

### Pipeline

- 8 API responses saved.
- 238 input records processed.
- 171 records retained after removing 67 duplicate source-prefixed IDs.
- 0 records rejected by the cleaning validation.

Deduplication uses the combination of source and API record ID.
It does not remove matching advertisements across different APIs.

### Student demand

- Finance: 36 respondents.
- Marketing & Sales: 34 respondents.
- IT & Data: 30 respondents.
- These three directions account for 40.0% of the synthetic sample.
- Career fairs attract interest from 143 respondents (57.2%).

### Employer exploration

- 34 distinct employer names and 77 advertisements in the final employer output.
- Finance: 36 interested respondents, 7 employer names and 9 advertisements.
- Legal & Compliance: 8 interested respondents but no identified employer names
  in this sample.

These findings support choosing employer contacts for further research.
They do not demonstrate increased partnerships, successful placements
or international-student eligibility.

## Dashboards

- [View the dashboard PDF](powerbi/PBi_Project_Dashboards.pdf)
- [Download the Power BI report](powerbi/Corvinus_Career_Partners.pbix)

## Transformation rules and development

Vacancies are processed using fixed SQL rules:

1. Identify career level from the title:
   internship, student, entry-level or review.
2. Apply the prototype's scope rules:
   candidate, review or outside scope.
3. Assign a career direction using English and Hungarian title keywords.
4. Identify employers from source-reported names or explicit phrases
   in advertisements published by known recruitment agencies.
5. Join employer results with student demand by career direction.

Rules use the first matching condition. A mixed role therefore receives
one primary direction. A candidate label does not confirm suitability
or eligibility.

### Exploratory analysis

During development, separate Athena queries were used to inspect
records and refine the rules. These queries are not required for
routine dashboard exports.

On the 2 December development snapshot:

- Initial direction rules left 51 of 130 candidate records unclassified.
- These records were exported and inspected.
- Additional terms included “szoftver”, “jogász”,
  “test automation” and “people & organization”.
- Revised rules assigned a direction to 120 of 130 candidates (92.3%).

This percentage measures classification coverage, not accuracy.
Historical results differ from the final snapshot because both
the collected advertisements and the rules changed.

### AI assistance

AI assisted with identifying English and Hungarian keywords,
finding explicit employer-name phrases, and developing code
and documentation.

The running pipeline does not call an AI model.
It applies the Python validation steps and fixed SQL rules.

The synthetic survey was generated with AI for demonstration.
It does not represent measured student preferences.

### Future maintenance

Keyword and employer-extraction rules may need updating when
new titles, agencies or wording appear.

Unknown career levels and directions remain labelled for review
rather than being treated as confirmed matches.

The Student Demand page summarises preferences and event interest.
The Employer Opportunities page provides an employer shortlist and
a career-direction filter.

Filtering Finance was checked against the exported results:
7 employer names, 9 advertisements and 36 interested respondents.

## Goal and KPIs

By 10 December 2026, the prototype should provide a university
career centre with a daily refreshed vacancy dataset and a
dashboard for exploring employer contacts alongside student demand.

| Category | KPI | Target | Measurement |
|---|---|---|---|
| Freshness | Age of the oldest collected record per source in the current dataset. | At most 25 hours: a daily cycle plus a one-hour delay allowance. | Athena freshness query using `source_fetched_at`. |
| Correctness | Duplicate record IDs and missing required fields in the cleaned dataset. | 0 duplicate source-prefixed IDs; 0 missing IDs, titles, texts or application URLs. | Athena record-count, distinct-ID and required-field checks. |
| Coverage | Preservation of survey responses and career directions in the survey summary. | 100% of responses and directions retained, including directions with no identified employers. | Compare survey counts with the aggregated output; inspect the LEFT JOIN export. |

Targets are prototype design requirements, not external service SLAs.
The SQL checks are run manually; they do not send automatic alerts.

Observed evidence:

- The 5 December quality check returned 173 records,
  173 distinct IDs and 0 records missing required fields.
- The survey comparison returned 250 responses and 13 directions
  in both the source and summary.
- The daily run on 6 December completed successfully;
  its cleaning report recorded 171 accepted records and 0 rejections.

These observations are individual checks, not a measured
long-term reliability rate.

## Expected business value

- Reduce repeated manual collection of employer advertisements.
- Help prioritise employer research by student career direction.
- Support choosing career-event formats from survey preferences.

Time savings, new partnerships and student placements have not
been measured. They would require a real survey and a pilot
with the career centre.

## Risks and mitigations

Probability and impact are qualitative assessments for this prototype.

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| API failures, rate limits or response changes interrupt ingestion. | Medium | High | Validate response structure, retain raw files and inspect CloudWatch logs before retrying. |
| Keyword rules misclassify roles or miss unfamiliar wording. | High | Medium | Keep review/unclassified labels and periodically inspect unmatched titles. |
| Employer extraction misses clients or matches multiple phrases. | Medium | High | Use explicit phrases, retain identification basis and review matches before outreach. |
| Synthetic preferences and a limited API sample lead to misleading conclusions. | High | High | Label demonstration data clearly; validate findings with a real survey and broader sampling before operational use. |
| A scheduled run fails while the previous cleaned snapshot remains available. | Medium | High | Check execution logs and dataset freshness; retain history for investigation. |
| Power BI displays an outdated manual export. | Medium | Medium | Record the snapshot date and repeat the Athena exports and Power BI refresh when updating the report. |

## Important limitations

- Daily API ingestion and cleaning are automated.
  Athena checks, CSV exports and Power BI updates are manual.
- Testing in AWS Academy depends on the lab environment and its restrictions.
  Unattended operation outside an active lab session has not been established.
- The API sample is not a complete picture of Hungary's internship market.
- JobData and Jooble provide different amounts of descriptive text.
- Source-prefixed IDs do not identify duplicate real-world vacancies
  across different APIs.
- Employer counts overlap across career directions and should not be
  added to obtain the total number of employers.
- Student counts repeat across employers in the combined output.
- Language requirements, work authorisation and eligibility for
  international students are not verified.
## Project files and dashboard updates

The repository contains two Lambda scripts, the consolidated Athena
SQL file, and the Power BI report with its PDF export.

The synthetic survey CSV is an input to the analysis.
API credentials are stored in Lambda environment variables.

API ingestion and cleaning run daily. Updating the dashboard requires
exporting the three Athena results to CSV and refreshing Power BI.
## Estimated AWS cost

AWS Pricing Calculator estimate for US East (N. Virginia).

| Service | Estimated monthly cost |
|---|---:|
| AWS Lambda — ingestion and cleaning | < $0.01 |
| Amazon Athena | $0.31 |
| Amazon S3 Standard | $0.01 |
| Outbound data transfer allowance | $0.09 |
| Amazon CloudWatch | < $0.01 |
| Amazon EventBridge scheduled rule | $0.00 |
| AWS Glue Data Catalog | < $0.01 |
| **Total** | **$0.42/month ≈ $5.04/year** |

Service amounts are rounded. The annual estimate is the monthly
total multiplied by 12.

[View the saved AWS Pricing Calculator estimate](https://calculator.aws/#/estimate?id=6e4802bd1c499c32e1d1237525158a48038a4582)

This is a preliminary infrastructure estimate, not an actual bill.
Paid API access, Power BI licensing and staff time are excluded.

**Cost efficiency:** scheduled batch processing avoids maintaining
an always-running server. Athena queries only the current cleaned
snapshot, while Power BI uses imported CSV results.
