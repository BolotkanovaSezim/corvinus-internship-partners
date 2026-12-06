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

The Student Demand page summarises preferences and event interest.
The Employer Opportunities page provides an employer shortlist and
a career-direction filter.

Filtering Finance was checked against the exported results:
7 employer names, 9 advertisements and 36 interested respondents.
