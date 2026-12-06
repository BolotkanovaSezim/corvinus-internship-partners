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
