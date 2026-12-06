# Corvinus Career Partners

**A data pipeline for choosing employer contacts and planning career events around student interests.**

I built this project to connect vacancy data with the decisions a university career centre makes: which employers to approach, which students a relationship could benefit, and what activity to propose.

[Dashboard PDF](powerbi/PBi_Project_Dashboards.pdf) · [Power BI report](powerbi/Corvinus_Career_Partners.pbix) · [SQL analysis](athena_analysis.sql)

## Contents

1. [Why I built this](#1-why-i-built-this)
2. [How the pipeline works](#2-how-the-pipeline-works)
3. [Data sources](#3-data-sources)
4. [How testing changed my approach](#4-how-testing-changed-my-approach)
5. [Validation and execution results](#5-validation-and-execution-results)
6. [Dashboard findings](#6-dashboard-findings)
7. [My recommendation for Corvinus](#7-my-recommendation-for-corvinus)
8. [Architecture and cost](#8-architecture-and-cost)
9. [Risks and remaining work](#9-risks-and-remaining-work)
10. [Project files and AI assistance](#10-project-files-and-ai-assistance)
11. [Future expansion](#11-future-expansion)

## 1. Why I built this

At career fairs in Hungary, I encountered employers whose opportunities were limited to Hungarian-speaking applicants. As an international student, I wanted to understand how universities could identify relevant employers and make those connections more useful to students.

I designed the project for the career centre’s employer relations team. It combines advertisements with student preferences to produce an employer research list and recommendations for career activities.

| Planning task | What I built |
|---|---|
| Find employers active in relevant fields. | Collection from two vacancy APIs and employer identification rules. |
| Compare employer activity with student interests. | SQL joins by career direction. |
| Choose an event format. | Analysis of career-fair, workshop, lecture and company-visit preferences. |

My goal for 10 December 2026 was to demonstrate scheduled collection, validate the resulting data, and develop a specific collaboration recommendation. A university data or IT owner would maintain the pipeline.

## 2. How the pipeline works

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

1. An EventBridge rule targets ingestion at **10:00 UTC daily**.
2. Ingestion saves API responses in S3 and invokes cleaning.
3. Cleaning validates fields, removes HTML and repeated source IDs, and checks that input files belong to one ingestion run.
4. It saves the current dataset, historical output and a cleaning report.
5. Athena classifies vacancies, identifies employers and joins survey aggregates.
6. I export three SQL results and refresh Power BI.

Collection and cleaning are scheduled. SQL checks, CSV exports and dashboard refreshes are manual. Raw files, timestamps and request IDs let me trace results back to their collection run.

## 3. Data sources

| Source | Collection scope | Constraint |
|---|---|---|
| [JobData](https://jobdataapi.com/docs/) | Internship advertisements in Hungary at SAP, Bosch, Citi and Morgan Stanley; one page per company. | Anonymous responses return at most 20 records per request. |
| [Jooble](https://jooble.org/api/about) | Two pages each for `intern` and `gyakornok` in Budapest. | Searches overlap; descriptions are snippets. |
| [Synthetic survey](student_career_survey.csv) | 250 fictional responses dated November 2026, covering 13 career directions and four event formats. | Generated preferences for demonstrating the analysis. |

The Jooble key is stored in a Lambda environment variable. The survey contains no real personal data.

Cleaning requires valid IDs, titles, texts and application URLs. Deduplication uses **source + API record ID**, so the same vacancy can still appear through different APIs.

## 4. How testing changed my approach

I used exploratory SQL queries to inspect records before finalising the transformation rules. Two checks directly changed the analysis.

### Test 1: why were titles left unclassified?

On the 2 December development sample, my first direction rules classified **79 of 130 candidate records**. The inspection query returned **51 unclassified records**, including titles such as:

| Title in the inspection output | What I needed to recognise |
|---|---|
| `Adminsztrációs gyakornok` | A spelling variant of an administration role. |
| `Projekt előkészítő gyakornok` | Project-related wording. |

I expanded the English and Hungarian keyword rules, including terms such as `szoftver`, `jogász`, `test automation` and `people & organization`.

The revised rules classified **120 of 130 candidates — 92.3% coverage**, leaving 10 unclassified.

This test showed where the dictionary was incomplete. Coverage measures how many records receive a direction; checking accuracy would also require manually labelled examples.

### Test 2: was the advertiser the actual employer?

I inspected an export of 120 classified candidate records and found advertisements published by agencies that named a different company in the title or text.

| Advertiser | Evidence in the advertisement | Employer identified |
|---|---|---|
| prodiak | `IBM-nél` in a Business Analyst Intern advertisement. | IBM |
| MADS Iskolaszövetkezet | `Customer Service Representative Intern (Italian) - Eaton` | Eaton |

Using the advertiser field alone would have put the agencies into the employer shortlist. I added explicit client-name patterns for known agencies and retained an `identification_basis` field in the output.

### Final transformation rules

| Step | Implementation |
|---|---|
| Career level | English/Hungarian title terms identify internship, student and entry-level roles. |
| Screening | Explicit scope rules; uncertain records remain labelled for review. |
| Career direction | First matching keyword rule assigns one primary direction. |
| Employer resolution | Source-reported names or explicit client phrases for known agencies. |
| Integration | Join by direction; preserve zero-employer directions in the demand overview. |

Keyword and agency rules may need updating as new wording appears.

## 5. Validation and execution results

I checked three categories in Athena.

| KPI | Target and basis | Observed result |
|---|---|---|
| **Freshness:** oldest collection timestamp per source. | **≤25 hours:** daily collection plus one hour for delays. | **0.38 hours; PASS** for both sources on 5 December. |
| **Correctness:** ID uniqueness and required fields. | **0 duplicate IDs; 0 missing required fields**, following the cleaning contract. | **173 records, 173 distinct IDs, 0 incomplete records** on 5 December. |
| **Coverage:** survey responses and directions retained. | **100% preserved** through aggregation. | **250/250 responses and 13/13 directions** on 5 December. |

<details>
<summary>See the Athena validation results</summary>

<img width="725" height="367" alt="Freshness check" src="https://github.com/user-attachments/assets/77ae3603-78e6-42c5-b711-1abfd224b566" />

<img width="713" height="395" alt="ID uniqueness and required-field check" src="https://github.com/user-attachments/assets/220bc41a-f18e-4dd5-8211-b0224701e21d" />

<img width="716" height="433" alt="Survey coverage check" src="https://github.com/user-attachments/assets/085f8851-1ff0-48fd-8592-9c78b682960e" />

</details>

AWS describes the concepts of [freshness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-DataFreshness.html), [completeness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Completeness.html) and [uniqueness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Uniqueness.html). My implementation uses Athena queries.

### Repeated execution

| Run | Input records | Repeated IDs removed | Accepted |
|---|---:|---:|---:|
| 5 December: manual run | 238 | 65 | 173 |
| 6 December: execution at the scheduled time | 238 | 67 | 171 |

On 6 December, the pipeline saved eight responses, rejected no records and completed ingestion in approximately **8.76 seconds**, including the cleaning invocation.

<details>
<summary>See the successful Lambda execution</summary>

<img width="959" height="482" alt="Successful manual Lambda execution on 5 December" src="https://github.com/user-attachments/assets/351fa18f-5d7f-4e52-bd88-5d46e893001e" />

</details>

The 6 December execution matched the expected schedule time, although the log does not identify its trigger. The three SQL validation checks need repeating on that newer snapshot.

The successful Lambda runs predate the final Python simplification, which also needs a fresh AWS run. The analytical queries in Section 7 were executed separately in Athena.

## 6. Dashboard findings

The report starts with student interests, then shows employer coverage. The screenshots are saved report exports; the recommendations in Section 7 use the separate analytical query results.

### Student career interests

<img width="1800" height="1032" alt="Student career interests and event preferences" src="https://github.com/user-attachments/assets/c6a848c0-50f6-4e13-9443-9def7dba429a" />

Finance, Marketing & Sales, and IT & Data account for **40.0% of the synthetic sample**. Career fairs are the most selected format at **57.2%**, followed by guest lectures, workshops and company visits.

I use the overall results to identify broad priorities, then examine direction-level preferences before recommending a specific activity. Respondents can select several event formats or none.

### Employer coverage

<img width="1800" height="1032" alt="Employer shortlist and student demand by career direction" src="https://github.com/user-attachments/assets/cfd4a7d1-3d6f-4aee-b41a-fa2f3e11bc8b" />

The employer output contains **34 names and 77 advertisements**, with identification basis retained.

Finance combines **36 interested respondents, 7 employer names and 9 advertisements**. I checked this combination through the Finance filter and exported results.

Legal & Compliance has **8 respondents and no identified employers**. I recommend expanding the search for this category before preparing an outreach list.

Employer counts overlap across directions, and student counts repeat across employer rows. Totals must therefore be calculated separately rather than added from the displayed rows.

## 7. My recommendation for Corvinus

**I recommend prioritising Bosch for broader, programme-relevant career engagement and treating SAP as the second employer research priority.**

### Employer ranking

| Employer | Advertisements | Career directions | Respondents in matching directions |
|---|---:|---:|---:|
| Bosch | **18** | **6** | **101** |
| SAP | 11 | 5 | 108 |
| Eventrend Project | 7 | 3 | 73 |
| Morgan Stanley | 4 | 2 | 66 |
| Intesa Sanpaolo Group | 3 | 3 | 76 |

<details>
<summary>See the employer-ranking result</summary>

<img width="748" height="329" alt="Athena employer ranking" src="https://github.com/user-attachments/assets/e6cf873e-e4e2-4dbf-bf17-c56f687322f6" />

</details>

Bosch contributes **23.4% of the employer output’s advertisements** and covers the most directions: Administration, Engineering, HR, IT & Data, Logistics, and Project & Operations. I selected it because its activity connects with several student groups.

SAP covers directions chosen by more respondents. This makes it a useful second case and shows why advertisement volume alone should not determine outreach.

These counts describe career-direction overlap, not employer preference. Both companies have dedicated JobData requests, so the ranking applies to my sample.

<details>
<summary>SQL: employer ranking</summary>

```sql
WITH employer_directions AS (
    SELECT
        employer,
        job_direction,
        SUM(advertisement_count) AS advertisements
    FROM career_partners.employer_opportunities
    GROUP BY employer, job_direction
)
SELECT
    e.employer,
    SUM(e.advertisements) AS advertisements,
    COUNT(*) AS career_directions,
    ARRAY_JOIN(
        ARRAY_AGG(e.job_direction ORDER BY e.job_direction),
        ', '
    ) AS directions,
    SUM(s.respondents) AS students_in_matching_directions
FROM employer_directions e
JOIN career_partners.event_interest s
    ON e.job_direction = s.preferred_direction
GROUP BY e.employer
ORDER BY advertisements DESC, career_directions DESC;
```

The initial aggregation prevents repeated counting of a direction’s respondents within one employer. Respondents can still overlap between employers.

</details>

### Build on the existing Bosch connection

Corvinus lists **Robert Bosch Kft. among its dual-education partners**.

[Source: Corvinus — corporate partners in dual education](https://www.uni-corvinus.hu/fooldal/kepzes/dualis-kepzes/vallalati-partnerek/)

I recommend building on this relationship and extending visible career activities to the programmes relevant to Bosch’s advertised roles.

As a Data Science in Business student, I have not personally encountered a Bosch workshop aimed at my programme or noticed the company at the career events I attended. Yet at least four of my friends currently work there. That experience motivated me to investigate how the university could make more use of these employment connections.

### Specific activities to propose

My second query connected employer directions with event preferences.

| Proposal | Evidence | Purpose |
|---|---|---|
| **Bosch Project & Operations workshop** | 2 advertisements; **13 of 19 respondents selected workshops — 68.4%**. | A practical task followed by discussion of relevant internship roles. |
| **Bosch logistics company visit** | 4 advertisements; **6 of 12 selected visits**, the leading format in this group. | Introduce students to the employer’s logistics operations and roles. |
| **SAP Marketing & Sales career-fair session** | 1 advertisement; **22 of 34 selected career fairs**. | Start with an introductory format before considering a larger recruitment activity. |

For Project & Operations, career fairs received even more selections than workshops: **17 of 19**. I recommend the workshop as a focused addition to broader career-fair engagement.

<details>
<summary>SQL: directions and event preferences</summary>

```sql
SELECT
    employer,
    job_direction,
    SUM(advertisement_count) AS advertisements,
    MAX(interested_students) AS interested_students,
    MAX(career_fair_interest) AS career_fair_interest,
    MAX(workshop_interest) AS workshop_interest,
    MAX(guest_lecture_interest) AS guest_lecture_interest,
    MAX(company_visit_interest) AS company_visit_interest
FROM career_partners.employer_engagement_overview
WHERE employer IN ('bosch', 'sap')
GROUP BY employer, job_direction
ORDER BY employer, interested_students DESC, advertisements DESC;
```

`MAX` preserves direction-level survey values without adding repeated counts. Event selections describe interest in a format, not willingness to attend with a specific company.

</details>

The synthetic survey supports this demonstration of the selection process. Before allocating resources, I would validate demand with real students and agree content, language and participation requirements with the employer. I would evaluate the pilot through attendance, feedback and staff preparation time.

## 8. Architecture and cost

| Choice | Reason |
|---|---|
| Lambda rather than an always-running server | Short, scheduled Python jobs. |
| S3 and Athena rather than a database server | Snapshot storage and SQL analysis over files. |
| EventBridge daily rule | Regular collection without manual initiation. |
| Glue Data Catalog | Table metadata for Athena; no Glue ETL job needed. |
| CloudWatch | Execution logs and metrics for investigation. |
| Power BI Desktop | Interactive report and PDF; imported data avoids repeated AWS queries while viewing. |

### AWS estimate

The saved estimate for **US East (N. Virginia)** is **$0.42/month**, or **$5.04/year** at unchanged usage.

| Component | Estimated monthly cost |
|---|---:|
| Athena | $0.31 |
| S3 Standard | $0.01 |
| Outbound data transfer allowance | $0.09 |
| Lambda | < $0.01 |
| CloudWatch | < $0.01 |
| EventBridge | $0.00 |
| Glue Data Catalog | < $0.01 |
| **Total, including rounding** | **$0.42** |

[Saved AWS Pricing Calculator estimate](https://calculator.aws/#/estimate?id=6e4802bd1c499c32e1d1237525158a48038a4582)

<details>
<summary>Estimate inputs and remaining budget checks</summary>

The configuration contains 210 Athena queries per day, 35 monthly requests per Lambda, 0.1 GB of S3 storage and 1 GB of outbound transfer.

These inputs need aligning with actual usage before operational budgeting. Lambda memory and duration inputs are absent from the CSV export.

API fees, Power BI licensing and staff time are excluded. Retaining more history increases storage.

</details>

## 9. Risks and remaining work

| Risk | Probability | Impact | Response |
|---|---|---|---|
| API failures, rate limits or response changes. | Medium | High | Retain raw responses and logs; add retries and failure notifications. |
| Incorrect classification or employer extraction. | High | High | Review a labelled sample and inspect employer matches. |
| Synthetic preferences or narrow sampling distort priorities. | High | High | Use a real survey and broaden collection. |
| Failed collection or an outdated dashboard export. | Medium | High | Check freshness and logs; record export dates and refresh Power BI. |

Employer eligibility, language requirements and work authorisation require verification. Advertisement counts do not establish available job places, and recently collected advertisements may already be closed.

Operation outside an active AWS Academy lab, sustained reliability, time savings and placement outcomes remain unmeasured.

## 10. Project files and AI assistance

| File | Contents |
|---|---|
| [lambda_ingest.py](lambda_ingest.py) | Collection, raw storage and cleaning invocation. |
| [lambda_clean.py](lambda_clean.py) | Validation, cleaning, deduplication, snapshots and reports. |
| [athena_analysis.sql](athena_analysis.sql) | Tables, transformation rules, joins, exports and checks. |
| [student_career_survey.csv](student_career_survey.csv) | Synthetic survey input. |
| [survey_generation_prompt.md](survey_generation_prompt.md) | Generation prompt and requested realism constraints. |
| [Power BI files](powerbi/) | Editable report and PDF. |

AI assisted with the synthetic survey, classification keywords, employer phrases, code and documentation. The survey prompt requested unique IDs, consistent programme languages and study years, varied preferences and no personal data.

The running pipeline uses fixed Python and SQL rules and makes no AI calls. The survey remains static until replaced.

## 11. Future expansion

I recommend adding a voluntary survey of employed students and interns, collecting **study programme, employer, role and employment type**.

This would add evidence of actual student employment to the advertised opportunities. It could reveal employers missing from the API sample and identify programme-level connections worth developing through mentoring, events or internship initiatives.

I would collect responses without names, publish aggregates and suppress small groups that could identify individuals. Findings would describe participating students rather than all Corvinus students.

The project now produces a named employer priority, proposed activities and traceable evidence behind the selection. A career-centre pilot would test whether this approach leads to useful events and reduces the work needed to prepare employer outreach.
