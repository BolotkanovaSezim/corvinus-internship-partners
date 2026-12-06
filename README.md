# Corvinus Career Partners

**Exploring employer partnerships that could lead to internships and graduate jobs for Corvinus students.**

I built an AWS pipeline that collects job advertisements, connects employer activity with student interests, and supports research into potential corporate partnerships.

The prototype produces an employer research list, career-direction analysis and a language-screened shortlist for English-speaking students.

[Dashboard PDF](powerbi/PBi_Project_Dashboards.pdf) · [Power BI report](powerbi/Corvinus_Career_Partners.pbix) · [SQL analysis](athena_analysis.sql)

## Contents

1. [Business problem and value](#1-business-problem-and-value)
2. [Pipeline architecture](#2-pipeline-architecture)
3. [Data sources and scope](#3-data-sources-and-scope)
4. [How testing changed the design](#4-how-testing-changed-the-design)
5. [Pipeline KPIs and execution evidence](#5-pipeline-kpis-and-execution-evidence)
6. [Dashboard findings](#6-dashboard-findings)
7. [Bosch: an example of partnership potential](#7-bosch-an-example-of-partnership-potential)
8. [International Students](#8-international-students)
9. [Business metrics and pilot evaluation](#9-business-metrics-and-pilot-evaluation)
10. [Cost](#10-cost)
11. [Risks and remaining work](#11-risks-and-remaining-work)
12. [Implementation and AI assistance](#12-implementation-and-ai-assistance)
13. [Future expansion](#13-future-expansion)

## 1. Business problem and value

A career centre needs to decide which employer relationships could lead to internships and graduate jobs for its students. Advertisements reveal employer activity; student preferences show where those opportunities overlap with demand.

I built this prototype to bring both into one research workflow. Long-term recruitment relationships are the intended outcome; events are one way to develop them.

| Stakeholder | Potential benefit |
|---|---|
| Career centre | Compare employers and prepare evidence-backed partnership proposals. |
| Students | Discover relevant employers and potential internship routes. |
| Employers | Connect recruitment needs with interested university students. |
| University data/IT owner | Maintain collection, credentials and analytical rules. |

**Goal:** by 10 December 2026, demonstrate daily collection and a report that supports employer research, meeting freshness, correctness and coverage criteria.

The proposed change is from repeated source-by-source searching to a shared employer list and traceable analysis.

## 2. Pipeline architecture

```mermaid
flowchart TD
    E["EventBridge daily rule"] --> I["Lambda: ingest"]
    A["JobData + Jooble APIs"] --> I
    I --> R["S3: raw JSON"]
    I --> C["Lambda: clean"]
    R --> C
    C --> S["S3: current JSONL + history"]
    C --> L["Cleaning report + CloudWatch"]
    S --> Q["Athena: analytical views"]
    U["S3: synthetic survey CSV"] --> Q
    Q --> X["Manual CSV exports"]
    X --> P["Power BI + employer analysis"]
```

1. An EventBridge rule targets ingestion at **10:00 UTC daily**.
2. Ingestion saves API responses and invokes cleaning.
3. Cleaning validates fields, removes HTML and repeated source IDs, and checks that input files belong to one ingestion run.
4. It writes the current dataset, historical output and a cleaning report.
5. Athena classifies vacancies, identifies employers and joins survey aggregates by career direction.
6. I run analytical queries, export dashboard results and refresh Power BI.

Collection and cleaning are scheduled. SQL checks, exports and dashboard refreshes are manual.

| Design choice | Reason |
|---|---|
| Daily batch collection | Employer research does not require second-by-second updates. |
| Lambda rather than an always-running server | Short Python jobs without server maintenance. |
| S3 and Athena rather than a database server | Snapshot storage and SQL analysis directly over files. |
| Glue Data Catalog | Table metadata for Athena; no Glue ETL job needed. |
| CloudWatch | Execution logs and metrics for investigating runs. |
| Power BI Desktop | Interactive report and PDF; imported results avoid repeated AWS queries while viewing. |

Resources: Python/boto3, SQL, Power BI and GitHub; observed ingestion used Python 3.13 and 128 MB in `us-east-1`.

## 3. Data sources and scope

| Source | Format and access | Scope |
|---|---|---|
| [JobData](https://jobdataapi.com/docs/) | Public API JSON with full descriptions. | Daily internship requests for Hungary: SAP, Bosch, Citi and Morgan Stanley; one page each. |
| [Jooble](https://jooble.org/api/about) | API-key access; JSON snippets. | Daily collection: two pages each for `intern` and `gyakornok` in Budapest. |
| [Synthetic survey](student_career_survey.csv) | Static project-owned CSV. | 250 fictional November 2026 responses: career interests, languages and event preferences. |

Anonymous JobData responses are capped at 20 records without further pagination. Jooble searches overlap. The survey is demonstration data, not measured Corvinus preferences.

The Jooble key stays in a Lambda environment variable. The survey contains no real personal data; external advertisement content remains subject to provider terms.

Cleaning validates IDs, titles, texts and URLs. Deduplication uses **source + API ID**, so cross-API copies of a vacancy can remain.

## 4. How testing changed the design

### Unclassified titles exposed missing vocabulary

On the 2 December sample, the first rules classified **79 of 130 candidate records**. An inspection export returned **51 unclassified records**, including `Adminsztrációs gyakornok` and `Projekt előkészítő gyakornok`.

I expanded the English/Hungarian rules with spelling variants and terms including `szoftver`, `jogász`, `test automation` and `people & organization`. The revised rules classified **120/130 — 92.3% coverage**, leaving 10 unclassified.

This tested assignment coverage. Accuracy would need comparison with manually labelled records.

### Advertisers were not always the hiring employers

Inspecting 120 classified candidate records revealed agency advertisements naming client companies:

| Advertiser | Evidence | Employer identified |
|---|---|---|
| prodiak | `IBM-nél` in a Business Analyst Intern advertisement. | IBM |
| MADS Iskolaszövetkezet | `Customer Service Representative Intern (Italian) - Eaton` | Eaton |

I added explicit agency-client patterns and retained `identification_basis`. Otherwise, the agencies would have entered the list as hiring employers.

Career level, scope and direction are classified separately; the first matching direction rule assigns one category. A LEFT JOIN preserves demand without employer matches. New wording requires rule review.

## 5. Pipeline KPIs and execution evidence

The acceptance checks cover three categories and are measured in Athena.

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

AWS describes [freshness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-DataFreshness.html), [completeness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Completeness.html) and [uniqueness](https://docs.aws.amazon.com/glue/latest/dg/dqdl-rule-types-Uniqueness.html). My implementation uses SQL checks rather than Glue Data Quality.

### Repeated processing

| Run | Input records | Repeated IDs removed | Accepted |
|---|---:|---:|---:|
| 5 December: manual run | 238 | 65 | 173 |
| 6 December: execution at the scheduled time | 238 | 67 | 171 |

On 6 December, the pipeline saved eight responses, rejected no records and completed ingestion in approximately **8.76 seconds**, including the cleaning invocation. Request IDs link raw files and history to the same run.

<details>
<summary>See the successful Lambda execution</summary>

<img width="959" height="482" alt="Successful manual Lambda execution on 5 December" src="https://github.com/user-attachments/assets/351fa18f-5d7f-4e52-bd88-5d46e893001e" />

</details>

The execution matched the expected schedule time, although the log does not identify its trigger. The three validation queries need repeating on the newer snapshot.

The successful Lambda runs predate the final Python simplification, which also needs a fresh AWS run. The business and language-screening queries below were executed separately in Athena.

## 6. Dashboard findings

These are saved report exports. The following sections use separate SQL results for deeper employer and language analysis.

### Student interests

<img width="1800" height="1032" alt="Student career interests and event preferences" src="https://github.com/user-attachments/assets/c6a848c0-50f6-4e13-9443-9def7dba429a" />

Finance, Marketing & Sales, and IT & Data account for **40.0%** of the synthetic sample. Career fairs lead event selections at **57.2%**; respondents could choose several formats or none.

### Employer coverage

<img width="1800" height="1032" alt="Employer shortlist and student demand by career direction" src="https://github.com/user-attachments/assets/cfd4a7d1-3d6f-4aee-b41a-fa2f3e11bc8b" />

The output contains **34 employer names and 77 advertisements**. The checked Finance filter shows **36 respondents, 7 names and 9 advertisements**.

Legal & Compliance has **8 respondents and no identified employers**: a gap for broader collection, rather than proof of absent opportunities.

Employer counts overlap across directions; student counts repeat across employers. Adding displayed rows would overstate totals.

## 7. Bosch: an example of partnership potential

**Bosch illustrates how the project could reveal potential for a broader recruitment relationship.**

### Why Bosch?

The employer-ranking query returned:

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

Bosch leads this sample in advertisement volume and direction breadth. Its roles cover Administration, Engineering, HR, IT & Data, Logistics, and Project & Operations, connecting the company with several student groups.

SAP provides a different example: its directions overlap with more respondents. Both student interests and advertisement activity matter in assessing potential partners.

The counts represent career interests, not employer preferences. Dedicated JobData requests for these companies also shape the ranking.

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

### An existing relationship to build on

Corvinus lists **Robert Bosch Kft. among its dual-education partners**.

[Source: Corvinus — corporate partners in dual education](https://www.uni-corvinus.hu/fooldal/kepzes/dualis-kepzes/vallalati-partnerek/)

This existing connection could support broader recruitment cooperation across programmes relevant to Bosch’s roles, subject to the university’s current arrangements and the employer’s interest.

As a Data Science in Business student, I have not personally encountered a Bosch workshop aimed at my programme or noticed the company at the career events I attended. Yet at least four of my friends currently work there. That experience prompted me to examine how the university could make these employment connections more accessible.

### Recruitment first; events as supporting activities

A longer-term relationship could connect relevant student profiles with application periods, recruitment requirements and recurring internship opportunities. The [language analysis below](#8-international-students) adds another perspective on Bosch’s potential relevance.

Events could support that recruitment relationship. The survey demonstrates how formats could be chosen:

| Activity | Evidence | Role in developing the relationship |
|---|---|---|
| Bosch Project & Operations workshop | 2 advertisements; **13 of 19 respondents selected workshops — 68.4%**. | Introduce practical tasks and expectations for relevant internship roles. |
| Bosch logistics company visit | 4 advertisements; **6 of 12 selected visits**, the leading format in this group. | Help students understand the work before applying. |
| SAP Marketing & Sales career-fair session | 1 advertisement; **22 of 34 selected career fairs**. | Establish an initial recruitment conversation. |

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

These examples use synthetic preferences. Real student demand and employer participation would need confirmation before organising activities.

## 8. International Students

My initial motivation also came from the language barriers I encountered at career fairs. My informal impression was that roughly **70% of the representatives I approached expected Hungarian-speaking candidates**. I did not record a formal count; this observation motivated me to inspect the language requirements in actual advertisements.

I added a separate analysis for students who know English but not Hungarian.

### Connect student needs with vacancy evidence

The synthetic survey contains **74 international respondents**, of whom **70 report knowing English but not Hungarian**. Four international respondents know both languages, so I use the language answers rather than nationality alone.

Among the 70 respondents without Hungarian, **15 chose Finance and 9 chose IT & Data**. These directions provide useful starting points for examining English-language opportunities.

### Inspect requirements before counting opportunities

My first search returned 52 records. Inspection exposed false matches: `magyarországi` and `Hungarian university` can describe location or student status rather than language requirements.

I reviewed 38 records mentioning English, retained 35 full descriptions and excluded three snippets with incomplete evidence.

The final SQL screening produced:

| Employer | Full descriptions mentioning English | Hungarian requirement not found | Hungarian also required |
|---|---:|---:|---:|
| Bosch | 18 | **17** | 1 |
| SAP | 11 | **8** | 3 |
| Morgan Stanley | 5 | **5** | 0 |
| Citi | 1 | **1** | 0 |
| **Total** | **35** | **31** | **4** |

<img width="744" height="146" alt="English-language advertisement screening result" src="https://github.com/user-attachments/assets/b6938ba0-324d-4219-b63e-4b59f669df4c" />

**The results show that English appears in advertised opportunities across several employers. This gives the project a second use: helping a university discover and assess potential partners for students who do not know Hungarian.**

The 31 advertisements form a shortlist for verification: English is mentioned and no explicit Hungarian requirement was found in the saved full text. This does not confirm English-only employment or work-authorisation eligibility.

This screening includes candidate roles marked `unclassified`, so its counts are not directly comparable with the direction-classified employer ranking.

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

The patterns were reviewed against the 6 December export. New wording requires further review. Snippets are excluded because they can omit requirements.

</details>

### What the examples reveal

**Bosch / Data Engineering.** Two advertisements describe Python data pipelines, SQL, Data Science and MLOps, with communication in an international team in English. German appears among preferred skills. This gives a concrete link to Data Science in Business and strengthens the earlier Bosch case beyond the number of advertisements alone.

**Morgan Stanley / Finance.** Three finance advertisements specify English without a Hungarian-language requirement found in the saved descriptions. Together with the synthetic Finance interest above, this illustrates how the same analysis could identify another employer worth examining for English-speaking students.

The review also found Hungarian requirements in three SAP advertisements and one Bosch advertisement. This is why the analysis needs to assess individual roles rather than label an entire company “English-speaking.”

### Potential use in career-fair planning

With verified employer information, Corvinus could use this approach to work towards a more balanced range of opportunities at career fairs. One possible ambition would be for **at least 50% of exhibitors to offer a confirmed opportunity accessible without Hungarian**.

This is a possible planning goal, not a measured result or a target derived from this sample. Employers can serve both language groups; progress would need an exhibitor list and verified role requirements.

## 9. Business metrics and pilot evaluation

I calculated the following decision metrics from the supplied Athena exports and survey. They describe the research output, not hiring outcomes.

| Metric | Calculation | Result and use |
|---|---|---|
| Demand coverage by career direction | Respondents with a specified direction represented in the employer output ÷ respondents with a specified direction. | **219/227 — 96.5%**. The remaining eight chose Legal & Compliance, identifying a collection gap. |
| Employer concentration | Bosch advertisements ÷ all advertisements in the employer output. | **18/77 — 23.4%**. Highlights Bosch as a potential case while showing concentration in selected sources. |
| Language-screening yield | Full descriptions mentioning English without a detected Hungarian requirement ÷ all reviewed full descriptions mentioning English. | **31/35 — 88.6%**. Measures the shortlist produced by this screen, not market-wide accessibility. |

The demand metric excludes 23 undecided respondents. Representation means at least one identified employer in the direction; it does not establish a suitable vacancy for every respondent.

For a real career-centre pilot, I would track:

| Business KPI | Measurement |
|---|---|
| Employer engagement conversion | Employers agreeing to a recruitment discussion ÷ employers approached. |
| Internship conversion | Confirmed internship starts ÷ students referred through the pilot, tracked by employer and intake. |
| Research time saved | Time to prepare comparable employer briefs before and after using the pipeline. |

These require outreach and placement records that the prototype does not contain. The first pilot would establish baselines before agreeing improvement targets.

## 10. Cost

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

These inputs need aligning with actual usage before operational budgeting. Lambda memory and duration inputs are absent from the CSV export.

API fees, Power BI licensing and staff time are excluded. Retaining history increases storage over time.

</details>

## 11. Risks and remaining work

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| API failures, rate limits or response changes. | Medium | High | Retain raw responses and logs; add retries and failure notifications. |
| Incorrect direction, employer or language classification. | High | High | Inspect labelled samples, retain evidence and review rules as wording changes. |
| Synthetic preferences and selected sources distort priorities. | High | High | Collect real survey responses and broaden employer sampling. |
| A failed run or outdated export leaves the report stale. | Medium | High | Check freshness and logs; date exports and refresh Power BI. |
| Public partnership information does not reflect its full current scope. | Medium | Medium | Confirm recruitment arrangements with the career centre and employer. |

Advertisement counts represent records, not available job places. Collection timestamps do not confirm that positions remain open. Other languages, qualifications and work-authorisation conditions need checking before student referrals.

Reliable operation outside an active AWS Academy lab, long-term success rates and actual employment benefits remain to be tested.

## 12. Implementation and AI assistance

| File | Contents |
|---|---|
| [lambda_ingest.py](lambda_ingest.py) | Collection, raw storage and cleaning invocation. |
| [lambda_clean.py](lambda_clean.py) | Validation, cleaning, deduplication, snapshots and reports. |
| [athena_analysis.sql](athena_analysis.sql) | Tables, classification, employer extraction, joins, exports and checks. |
| [student_career_survey.csv](student_career_survey.csv) | Synthetic survey input. |
| [survey_generation_prompt.md](survey_generation_prompt.md) | GenAI prompt and requested realism constraints. |
| [Power BI files](powerbi/) | Editable report and PDF. |

The additional analytical queries are included in the expandable blocks above.

AI assisted with the synthetic survey, classification keywords, employer phrases, code and documentation. The prompt requested unique IDs, consistent programme languages and study years, varied preferences and no personal data.

The running pipeline applies fixed Python and SQL rules and makes no AI calls. I developed the project individually; a university pilot would additionally require a career-centre owner and employer participation.

## 13. Future expansion

I would add a voluntary survey of employed students and interns, collecting **study programme, employer, role and employment type**.

This would reveal where students already gain experience, including employers missing from the API sample. Programme-level patterns could guide recurring internship recruitment, mentoring and employer contacts.

I would collect responses without names, publish aggregates and suppress small groups that could identify individuals. Findings would describe participating students rather than all Corvinus students.

The prototype now supports a complete employer-research process: collect opportunities, identify relevant companies, connect them with student interests and examine potential recruitment relationships. The next business test is whether those findings lead to employer discussions, internship access and, eventually, confirmed student placements.
