# Corvinus Career Partners

**Connecting employer activity with student interests to explore long-term internship and recruitment partnerships.**

I built an AWS pipeline that collects job advertisements, identifies employers and connects their activity with student preferences. The output helps a university career centre investigate potential partners, understand gaps in coverage and examine opportunities for English-speaking students.

[Dashboard PDF](powerbi/PBi_Project_Dashboards.pdf) · [Power BI report](powerbi/Corvinus_Career_Partners.pbix) · [SQL analysis](athena_analysis.sql) · [KPI queries](kpi_checks_Athena.sql)

## Contents

1. [Business problem and value](#1-business-problem-and-value)
2. [Pipeline architecture](#2-pipeline-architecture)
3. [Data sources](#3-data-sources)
4. [Implementation](#4-implementation)
5. [How exploratory queries improved the analysis](#5-how-exploratory-queries-improved-the-analysis)
6. [KPIs, validation and repeated execution](#6-kpis-validation-and-repeated-execution)
7. [Dashboards: from student demand to employer research](#7-dashboards-from-student-demand-to-employer-research)
8. [Bosch: potential for broader cooperation](#8-bosch-potential-for-broader-cooperation)
9. [Opening opportunities for international students](#9-opening-opportunities-for-international-students)
10. [Business value and measurement](#10-business-value-and-measurement)
11. [Cost](#11-cost)
12. [Risks and limitations](#12-risks-and-limitations)
13. [Future expansion](#13-future-expansion)
14. [AI assistance](#14-ai-assistance)

## 1. Business problem and value

A university career centre needs to understand which employers offer relevant opportunities and where stronger relationships could benefit students. Vacancy advertisements provide evidence of employer activity, but that evidence is spread across sources and is not automatically connected with student interests.

I designed this project to support the research behind partnership decisions. The intended outcome is a stronger route to internships and graduate employment. Career events can help develop those relationships, but they are not the final objective.

| Stakeholder | Potential value |
|---|---|
| Career centre | Compare employers and prepare partnership proposals using a shared evidence base. |
| Students | Discover employers and opportunities relevant to their interests and language knowledge. |
| Employers | Connect recruitment needs with interested university students. |
| University data/IT owner | Maintain collection, credentials and analytical rules. |

The proposed workflow moves from searching separate sources repeatedly to reviewing a refreshed employer list, comparing career directions and investigating selected opportunities.

**Goal:** by 10 December 2026, demonstrate daily vacancy collection and a report supporting employer research, with measurable freshness, reliability, correctness, coverage and cost criteria.

## 2. Pipeline architecture

```mermaid
flowchart TD
    E["EventBridge daily rule"] --> I["Lambda: ingest"]
    A["JobData + Jooble APIs"] --> I
    I --> R["S3: raw JSON"]
    I --> C["Lambda: clean"]
    R --> C
    C --> S["S3: current JSONL + history"]
    C --> L["Cleaning report (S3) + CloudWatch"]
    S --> Q["Athena: analytical views"]
    L --> Q
    U["S3: synthetic survey CSV"] --> Q
    Q --> X["Manual CSV exports"]
    X --> P["Power BI + employer analysis"]
```

An EventBridge rule targets ingestion at **10:00 UTC daily**. Ingestion saves the responses before invoking cleaning. Athena reads the cleaned files, the survey and the cleaning reports (used for the KPIs), while Power BI presents manually exported results.

**Scheduled:** API collection and cleaning.  
**Manual:** SQL checks, analytical queries, exports and dashboard refresh.

| Design choice | Reason |
|---|---|
| Daily batch collection | Partnership research does not require second-by-second updates. |
| Lambda rather than an always-running server | Short Python jobs without server maintenance. |
| S3 and Athena rather than a database server | Snapshot storage and SQL directly over files. |
| JSON/JSONL files rather than Parquet | A snapshot is small (hundreds of KB), so Parquet and partitioning would not save measurable cost. For much larger data I would convert to partitioned Parquet in the cleaning step. |
| Glue Data Catalog | Table metadata for Athena; no Glue ETL job needed. |
| CloudWatch | Execution logs and metrics for investigation. |
| Power BI Desktop | Interactive analysis and a PDF; imported results avoid repeated AWS queries while viewing. |

The project uses Python, boto3, SQL, Power BI and GitHub. The observed ingestion configuration used Python 3.13 and 128 MB memory in `us-east-1`.

## 3. Data sources

| Source | Format and access | Collection scope |
|---|---|---|
| [JobData](https://jobdataapi.com/docs/) | Public API JSON with full descriptions. | Daily internship requests for Hungary: SAP, Bosch, Citi and Morgan Stanley; one page each. |
| [Jooble](https://jooble.org/api/about) | API-key access; JSON snippets. | Two pages each for `intern` and `gyakornok` in Budapest. |
| [Synthetic survey](student_career_survey.csv) | Static project-owned CSV. | 250 fictional responses covering career interests, languages and event preferences. |

Anonymous JobData responses are capped at 20 records without further pagination. Jooble searches overlap. The survey demonstrates the analysis rather than measuring actual Corvinus preferences.

The Jooble key stays in a Lambda environment variable. The survey contains no real personal data. External advertisement content remains subject to provider terms.

## 4. Implementation

I separated collection, cleaning and analysis so each stage can be inspected independently.

### Collection: preserve the source evidence

[lambda_ingest.py](lambda_ingest.py) requests both APIs and stores their original responses in S3. Files are organised by source, search and ingestion run. Each run makes eight API calls (four JobData, four Jooble).

The function records collection timestamps and response counts, then invokes cleaning synchronously. Invalid responses or a cleaning error stop the execution rather than reporting success. Both Jooble pages are requested and saved in every run, even if the first page is empty, so a complete set of files always exists for the cleaning step.

### Cleaning: create a consistent snapshot

[lambda_clean.py](lambda_clean.py) handles the different API field names and creates a common record structure.

It:

- Validates IDs, titles, texts and application URLs.
- Removes HTML, decodes entities and normalises whitespace.
- Removes repeated source-prefixed IDs.
- Checks that the selected input files belong to one ingestion run.
- Saves historical output before replacing the current snapshot.
- Writes a report containing accepted, rejected and duplicate counts and the oldest and newest collection time. The KPI queries read these reports.

Deduplication uses **source + API ID**. The same underlying vacancy can therefore remain across different APIs.

### SQL: connect advertisements with student demand

[athena_analysis.sql](athena_analysis.sql) defines the source tables and analytical views.

| Transformation | Purpose |
|---|---|
| Career-level classification | Identify internship, student and entry-level roles. |
| Screening | Separate candidates from outside-scope and review records. |
| Career-direction rules | Assign one primary category using the first matching title rule. |
| Employer resolution | Use source names or explicit client phrases from known agencies. |
| Survey aggregation | Count respondents and event preferences by direction. |
| Integration | Connect employer activity with demand; preserve zero-employer directions in the overview. |

Three outputs feed Power BI: student demand, employer engagement and direction coverage. Additional queries examine employer rankings and language requirements.

## 5. How exploratory queries improved the analysis

### Missing vocabulary

During initial testing, the first direction rules classified **79 of 130 candidate records**. An inspection export returned **51 unclassified records**, including `Adminsztrációs gyakornok` and `Projekt előkészítő gyakornok`.

I expanded the English/Hungarian rules with spelling variants and terms such as `szoftver`, `jogász`, `test automation` and `people & organization`.

The revised rules classified **120/130 — 92.3% coverage**, leaving 10 unclassified. This measures assignment coverage; accuracy would require manually labelled examples.

### Agency names versus hiring employers

Inspecting 120 classified candidate records revealed advertisements where the agency and hiring company differed.

| Advertiser | Evidence in the advertisement | Employer identified |
|---|---|---|
| prodiak | `IBM-nél` in a Business Analyst Intern advertisement. | IBM |
| MADS Iskolaszövetkezet | `Customer Service Representative Intern (Italian) - Eaton` | Eaton |

I added agency-client patterns and retained `identification_basis`. This makes it possible to distinguish source-reported names from employers extracted from advertisement text.

Both checks changed the rules used by the final analysis. New titles and agency wording will require further review.

## 6. KPIs, validation and repeated execution

The project measures five KPIs from five categories. Every target has a basis in the pipeline design, in my own measurements, or in my cost estimate. All queries are in [`kpi_checks_Athena.sql`](kpi_checks_Athena.sql). They read the cleaning report that `lambda_clean.py` writes to S3 after every run (table `cleaning_reports`, view `kpi_run_history`) and the curated data, so the KPIs are calculated from the pipeline's own outputs.

### 6.1 KPI table

| # | Category | KPI | Target | How measured | Basis for the target |
|---|---|---|---|---|---|
| K1 | Freshness | Refresh cadence: gap between two consecutive recorded runs | ≤ 25 h | `LAG(processed_ts)` over `kpi_run_history` | EventBridge runs once a day (24 h) plus 1 h allowance for API delay. A run takes about 9 s. The actual age of the data per source is checked separately in [`athena_analysis.sql`](athena_analysis.sql) (section 7, freshness check). |
| K2 | Reliability | Share of days with a recorded run | ≥ 95% | Days with a cleaning report ÷ days since the start | At most 1 missed day in 20. 100% is not realistic: the job APIs offer no SLA and the schedule depends on the AWS Academy session being open. |
| K3 | Correctness | (a) duplicate IDs and incomplete records in the curated data; (b) rejected records | (a) 0 and 0; (b) ≤ 1% | (a) `COUNT(*) - COUNT(DISTINCT record_id)` and blank checks on `vacancies`; (b) `rejected_records ÷ input_records` | (a) The cleaning step removes duplicate IDs and rejects invalid records, so anything above 0 means a fault. (b) 0 rejected out of 1066 records in the test runs; 1% (about 2 of 238) allows a few invalid records and flags a rise in invalid records in completed runs. |
| K4 | Coverage | (a) candidate ads with a career direction; (b) students whose direction has at least one employer | (a) ≥ 90%; (b) ≥ 90% | (a) `classified ÷ candidates` on `vacancies_enriched`; (b) survey joined with `employer_opportunities` | (a) 120 of 130 (92.3%) after the rules were tuned; the target sits just below that level. (b) The largest direction (Finance) is 36/227 = 15.9% of students, so an uncovered large direction would drop coverage below 90%. |
| K5 | Cost | Monthly AWS cost | ≤ $1.00 | AWS billing / Cost Explorer | AWS Pricing Calculator estimate of $0.42 per month ([link](https://calculator.aws/#/estimate?id=6e4802bd1c499c32e1d1237525158a48038a4582)), with about 2x headroom. |

### 6.2 Results

**Initial measurement, 2 to 9 December 2026 (test period, before daily operation):**

| KPI | Target | Result | Status |
|---|---|---|---|
| K1 | ≤ 25 h | Longest gap 71 h (between 2 and 5 December) | Not met |
| K2 | ≥ 95% | 3 of 8 days (37.5%) | Not met |
| K3a | 0 and 0 | 171 records, 0 duplicate IDs, 0 incomplete (snapshot of 6 December) | Met |
| K3b | ≤ 1% | 0 rejected of 1066 input records (0.0%) | Met |
| K4a | ≥ 90% | 110 of 123 candidate ads (89.4%) | Slightly below target |
| K4b | ≥ 90% | 219 of 227 students (96.5%) | Met |
| K5 | ≤ $1.00 | $0.42 estimated; the actual bill was not checked | Estimate within target |

**Interpretation.** The data-quality KPIs (K3, K4b) are met. K1 and K2 are not met in the test period. The test period included manual runs and a run at the scheduled time on 6 December, but no runs happened on 3, 4, 7, 8 and 9 December. The AWS Academy lab has to be open for the schedule to run, and I did not open it on those days. This is a real limit of the lab setup; a production version would run in a normal AWS account. K4a is 0.6 percentage points below the target: new job titles appear every day and not all match my keyword rules, so the KPI shows when the rules need an update.

**Measurement on 10 December** (run at the scheduled time with the final code, 10:00 UTC): 242 input records, 174 accepted, 68 repeated IDs removed, 0 rejected. K3b: 0 of 242 (0.0%), target met. K1 becomes available after the second recorded run. K2 is calculated over completed days and can first be calculated on 11 December, using the result for 10 December. The queries are in `kpi_checks_Athena.sql`.

### 6.3 Evidence that the pipeline runs repeatedly

Eight runs are recorded in `kpi_run_history` (`SELECT * FROM career_partners.kpi_run_history ORDER BY processed_ts;`). Times are UTC. Runs 7 and 8 happened at the scheduled time of 10:00 UTC; the earlier runs were started by hand during development.

| # | Run time | Trigger | Input records | Repeated IDs removed | Accepted | Rejected |
|---|---|---|---:|---:|---:|---:|
| 1 | 2026-12-02 19:19 | Manual test | 38 | 0 | 38 | 0 |
| 2 | 2026-12-02 20:07 | Manual test | 38 | 0 | 38 | 0 |
| 3 | 2026-12-02 20:59 | Manual test | 38 | 0 | 38 | 0 |
| 4 | 2026-12-02 21:09 | Manual test | 238 | 60 | 178 | 0 |
| 5 | 2026-12-02 22:26 | Manual test | 238 | 60 | 178 | 0 |
| 6 | 2026-12-05 21:36 | Manual reference run | 238 | 65 | 173 | 0 |
| 7 | 2026-12-06 10:00 | At scheduled time (10:00 UTC) | 238 | 67 | 171 | 0 |
| 8 | 2026-12-10 10:00 | At scheduled time (10:00 UTC) | 242 | 68 | 174 | 0 |

The run at the scheduled time on 6 December saved eight responses, rejected no records and completed ingestion in approximately **8.76 seconds**, including the cleaning invocation. Request IDs link raw files and historical output to the same run.

<details>
<summary>Earlier validation screenshots (previous snapshot, 173 records, run of 5 December)</summary>

<img width="725" height="367" alt="Freshness check" src="https://github.com/user-attachments/assets/77ae3603-78e6-42c5-b711-1abfd224b566" />

<img width="713" height="395" alt="ID uniqueness and required-field check" src="https://github.com/user-attachments/assets/220bc41a-f18e-4dd5-8211-b0224701e21d" />

<img width="716" height="433" alt="Survey coverage check" src="https://github.com/user-attachments/assets/085f8851-1ff0-48fd-8592-9c78b682960e" />

<img width="959" height="482" alt="Successful manual Lambda execution" src="https://github.com/user-attachments/assets/351fa18f-5d7f-4e52-bd88-5d46e893001e" />

</details>

AWS describes [freshness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-DataFreshness.html), [completeness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Completeness.html) and [uniqueness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Uniqueness.html). My implementation uses SQL checks rather than Glue Data Quality.

### 6.4 Limits of the KPIs

- K2 counts any day with a cleaning report, including a day when I started a run by hand.
- K1 measures the gap between recorded runs, not the age of the data. The age per source is checked in `athena_analysis.sql`.
- K4a measures that a direction was assigned, not that it is correct. Checking accuracy would need a manually labelled sample.
- K4b uses a synthetic survey, so it shows the method, not real student demand.
- K5 uses the estimate from the Pricing Calculator, not a real bill.

## 7. Dashboards: from student demand to employer research

I built two Power BI pages for different stages of the career centre’s research. The first establishes priorities; the second connects those priorities with employers.

### Student Career Interests: where should research focus?

<img width="1800" height="1032" alt="Student career interests and event preferences" src="https://github.com/user-attachments/assets/c6a848c0-50f6-4e13-9443-9def7dba429a" />

This page brings the size of the survey, preferred directions and event interest into one view. It helps distinguish broad student demand from smaller groups that could otherwise receive less attention.

Finance, Marketing & Sales, and IT & Data account for **40.0% of the synthetic sample**. Those results could guide the fields covered in employer research. Event preferences add context for later engagement once relevant employers have been identified.

Career fairs lead selections at **57.2%**. Respondents could choose several formats or none, so the event counts are not mutually exclusive.

### Employer Opportunities: which relationships deserve investigation?

<img width="1800" height="1032" alt="Employer shortlist and student demand by career direction" src="https://github.com/user-attachments/assets/cfd4a7d1-3d6f-4aee-b41a-fa2f3e11bc8b" />

The second page turns advertisements into a filterable research list. It combines employer names, directions, advertisement counts and identification basis with a demand-and-coverage table.

The output contains **34 names and 77 advertisements**. Filtering Finance gives **36 respondents, 7 employer names and 9 advertisements**; I checked these figures against the exports.

Legal & Compliance shows the opposite situation: **8 respondents and no identified employers**. That is a collection gap worth investigating, rather than proof that no opportunities exist.

Bosch appears repeatedly across the shortlist, including HR, Logistics, Engineering and IT & Data. This raised the next analytical question: how broad is its activity, and what could that mean for a university relationship?

The screenshots are saved report exports. The following sections use separate SQL results. Employer counts overlap across directions, and student counts repeat across employers, so displayed rows should not be added into totals.

## 8. Bosch: potential for broader cooperation

Bosch provides a worked example of how the project could support partnership research beyond the dashboard.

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

Bosch leads this sample in advertisement volume and direction breadth. Its six directions connect with several student groups, making it a useful case for exploring broader recruitment cooperation.

SAP covers directions chosen by more respondents. The comparison shows why both employer activity and student interests matter. These are direction overlaps, not preferences for a particular company; dedicated JobData requests also shape the sample.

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

The initial aggregation prevents repeated counting of a direction’s respondents within one employer. Respondents can overlap between employers.

</details>

Corvinus already lists **Robert Bosch Kft. among its dual-education partners**.

[Source: Corvinus — corporate partners in dual education](https://www.uni-corvinus.hu/fooldal/kepzes/dualis-kepzes/vallalati-partnerek/)

The results suggest potential to develop that connection across programmes relevant to Bosch’s roles. Cooperation could include recurring internship recruitment, clearer information about candidate requirements and activities that introduce students to the work.

The event analysis illustrates possible formats:

| Example activity | Evidence from the synthetic survey |
|---|---|
| Bosch Project & Operations workshop | 2 advertisements; **13 of 19 respondents selected workshops — 68.4%**. |
| Bosch logistics company visit | 4 advertisements; **6 of 12 selected visits**, the leading format in this group. |
| SAP Marketing & Sales career-fair session | 1 advertisement; **22 of 34 selected career fairs**. |

Career fairs were even more popular than workshops among Project & Operations respondents: **17 of 19**. A focused workshop could complement broader recruitment engagement.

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

`MAX` retains direction-level survey values without adding repeated counts. Event preferences describe formats, not demand for a particular employer.

</details>

These examples demonstrate how engagement could be planned around recruitment opportunities. A real survey and employer participation would be needed before organising activities. The [language analysis below](#9-opening-opportunities-for-international-students) adds another perspective on Bosch’s relevance.

## 9. Opening opportunities for international students

At career fairs, representatives often told me that the jobs they offered required Hungarian. My informal estimate was around **70% of the employers I approached**. The barrier concerned job requirements, which motivated me to inspect the language conditions in advertisements.

The synthetic survey contains **74 international respondents**, including **70 who know English but not Hungarian**. Four know both languages, so I use language answers rather than nationality alone. Among the 70 without Hungarian, **15 chose Finance and 9 chose IT & Data**.

### What the advertisements reveal

A broad search initially matched location and student-status phrases such as `magyarországi` and `Hungarian university`. I refined the screening to examine language evidence rather than count every mention.

Of 38 records mentioning English, 35 contained full descriptions. The final query returned:

| Employer | Full descriptions mentioning English | Hungarian requirement not found | Hungarian also required |
|---|---:|---:|---:|
| Bosch | 18 | **17** | 1 |
| SAP | 11 | **8** | 3 |
| Morgan Stanley | 5 | **5** | 0 |
| Citi | 1 | **1** | 0 |
| **Total** | **35** | **31** | **4** |

<img width="744" height="146" alt="English-language advertisement screening result" src="https://github.com/user-attachments/assets/b6938ba0-324d-4219-b63e-4b59f669df4c" />

**These results demonstrate another use of the project: discovering potential employer relationships around opportunities for English-speaking students.**

The 31 advertisements mention English without an explicit Hungarian requirement found in the saved full text. They remain candidates for verification, rather than confirmed English-only roles. This screening also includes `unclassified` candidates, so its counts differ from the direction-classified employer list.

<details>
<summary>SQL: English-language opportunity screening</summary>

```sql
WITH english_descriptions AS (
    SELECT
        advertiser AS employer,
        LOWER(description_text) AS description
    FROM career_partners.vacancies_enriched
    WHERE screening_status = 'candidate'
        AND text_type = 'full_description'
        AND REGEXP_LIKE(
            LOWER(description_text),
            'english|angol'
        )
),
language_screening AS (
    SELECT
        employer,
        CASE WHEN REGEXP_LIKE(
            description,
            'fluen(t|cy) in hungarian|proficien(t|cy) in hungarian|angol és magyar nyelven|magyar és angol nyelven|magyar nyelvtudás|magyar nyelvismeret|hungarian (is )?(required|mandatory)'
        )
        THEN 1 ELSE 0 END AS hungarian_required
    FROM english_descriptions
)
SELECT
    employer,
    COUNT(*) AS english_description_ads,
    SUM(
        CASE WHEN hungarian_required = 0
        THEN 1 ELSE 0 END
    ) AS hungarian_requirement_not_found,
    SUM(hungarian_required) AS hungarian_also_required
FROM language_screening
GROUP BY employer
ORDER BY hungarian_requirement_not_found DESC, employer;
```

Patterns were reviewed against the exported descriptions. New wording requires review; snippets are excluded because they can omit requirements.

</details>

Bosch again has the largest count. Two Data Engineer advertisements describe Python pipelines, SQL, Data Science and MLOps, with communication in an international team in English. This strengthens the earlier partnership case through specific roles related to Data Science in Business.

Morgan Stanley provides a second example: three Finance advertisements specify English without a Hungarian-language requirement found in the saved descriptions. This illustrates how the same method could identify relevant opportunities in another field.

With employer confirmation, the project could also support more balanced career-fair participation. An illustrative ambition might be **at least 50% of exhibitors offering a confirmed opportunity accessible without Hungarian**. This is a possible future goal, not a result of the current analysis; employers can serve both language groups.

## 10. Business value and measurement

The main potential benefit for the career centre is less repeated collection and preparation work. Advertisements, employer names and direction comparisons are already assembled, leaving staff more time to verify opportunities and develop relationships.

The project does not reveal how Corvinus currently establishes every partnership. It demonstrates an additional evidence base that could support that process.

### What can already be measured

The pipeline KPIs (freshness, reliability, correctness, coverage, cost) are defined in [section 6](#6-kpis-validation-and-repeated-execution). The business metrics below use the same data.

| Metric | Calculation | Result |
|---|---|---|
| Demand coverage by direction (KPI K4b) | Respondents whose specified direction appears in the employer output ÷ respondents with a specified direction. | **219/227 — 96.5%**. The gap is Legal & Compliance. |
| Employer concentration | Bosch advertisements ÷ all advertisements in the employer output. | **18/77 — 23.4%**. Highlights both activity and sample concentration. |
| Language-screening yield | Full descriptions mentioning English without a detected Hungarian requirement ÷ all reviewed full descriptions mentioning English. | **31/35 — 88.6%**. Describes this screening output, not market-wide accessibility. |

The demand metric excludes 23 undecided respondents. Representation means employer evidence in a direction, not a suitable role for every student.

### Measuring improvement in career-centre work

To quantify time savings, I would compare the same employer-research task with and without the pipeline: collect advertisements, identify hiring companies and prepare a direction-level brief.

**Hours saved per research cycle = (manual minutes − pipeline-assisted minutes) ÷ 60.**

I have not yet timed this with the career centre, so I cannot report a measured reduction in working hours.

Two further outcome measures would be:

- **Employer engagement conversion:** employers agreeing to a recruitment discussion ÷ employers approached.
- **Internship conversion:** confirmed internship starts ÷ students referred through the pilot, tracked by employer and intake.

The first pilot would establish baselines before improvement targets are agreed.

## 11. Cost

The saved AWS Pricing Calculator estimate for **US East (N. Virginia)** is **$0.42/month**, or **$5.04/year** at unchanged usage.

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

These inputs were set before the final design and were not recalculated afterwards. The pipeline itself runs about 30 times per month (one scheduled run per day). Lambda memory and duration inputs are absent from the CSV export.

API fees, Power BI licensing and staff time are excluded. Retaining history increases storage over time.

</details>

## 12. Risks and limitations

Probability and impact use Low, Medium and High ratings.

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| Scheduled runs missed because the AWS Academy lab is not open | High (it happened, see section 6) | Medium | Open the lab every morning before 10:00 UTC; a production version would run in a normal AWS account. Missed days are counted in KPI K2. |
| API failure or changed response format | Medium | High | Raw files and logs are retained. Check CloudWatch logs and missing run reports for failed runs. Use the rejection rate to monitor invalid records in completed runs. Retries and alerts are planned, not yet implemented. |
| Incorrect classification or extraction | High | High | Review samples and update rules. KPI K4a shows when coverage drops. |
| Biased priorities from synthetic or limited data | High | High | Collect real responses and broaden sources. |
| Outdated manual dashboard export | Medium | Medium | Check freshness and record export versions. |
| Assumed eligibility or partnership scope | Medium | High | Verify requirements and arrangements with employers. |

Advertisement counts are records, not available job places. Collection timestamps do not confirm that vacancies remain open. Other languages, qualifications and work-authorisation conditions need checking before referrals.

Long-term success rates outside an active AWS Academy lab and actual employment benefits remain to be tested.

## 13. Future expansion

I know at least four friends currently working at Bosch, and several classmates also work at the same companies. These observations suggest another source of internal evidence: where students already gain experience.

A voluntary employment survey could collect **study programme, employer, role and employment type**. Combined with vacancy data, it could reveal programme-level employer connections and companies missing from the API sample.

Those patterns could support recurring recruitment, mentoring or programme-specific cooperation. Results would describe respondents rather than all Corvinus students.

I would collect responses without names, publish aggregates and suppress small groups that could identify individuals.

## 14. AI assistance

I used AI to generate the [synthetic survey](survey_generation_prompt.md) and help analyse SQL query results during rule development.

I ran exploratory queries in Athena and uploaded the exported results to AI. It helped identify:

- Career-direction keywords in vacancy titles left unclassified by the initial rules.
- Client-company names and matching phrases in advertisements published by agencies such as Prodiák and Mind-Diák.
- Wording that indicates language requirements, separating it from references to locations or university enrolment.

I used these suggestions to write and refine the SQL categorisation rules.
