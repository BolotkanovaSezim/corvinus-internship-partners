## 11. My recommendation: expand engagement with Bosch

**I recommend that Corvinus prioritise Bosch for broader career engagement across relevant programmes.**

I based this recommendation on employer activity, overlap with student interests, and the university’s existing connection with Bosch.

### Which employers stand out?

My first query grouped advertisements by employer and connected their career directions with the survey.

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

Bosch accounts for **23.4% of the 77 advertisements** and covers the most directions: Administration, Engineering, HR, IT & Data, Logistics, and Project & Operations. I selected it as the main case because this breadth creates several opportunities for programme-specific engagement.

SAP is my second research priority. Its directions overlap with more respondents, showing why advertisement volume alone should not determine the shortlist.

The respondent counts describe career interests, not employer preferences. Both companies also have dedicated JobData requests, so this ranking applies to my collected sample.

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

### Why expand the Bosch relationship?

Corvinus already lists **Robert Bosch Kft. as a dual-education partner**.

[Source: Corvinus — corporate partners in dual education](https://www.uni-corvinus.hu/fooldal/kepzes/dualis-kepzes/vallalati-partnerek/)

I recommend building on this connection and extending visible career activities to the programmes relevant to Bosch’s advertised roles.

As a Data Science in Business student, I have not personally encountered a Bosch workshop aimed at my programme or noticed the company at the career events I attended. Yet at least four of my friends currently work there. This is my experience rather than a complete record of university events, but it explains why I chose to investigate the relationship.

### What should the career centre propose?

My second query compared employer directions with event preferences. I selected three concrete actions:

| Proposed activity | Evidence | Reason for the choice |
|---|---|---|
| **Bosch Project & Operations workshop** | 2 advertisements; **13 of 19 respondents selected workshops — 68.4%**. | Combine a practical task with an introduction to relevant internship roles. |
| **Bosch logistics company visit** | 4 advertisements; **6 of 12 selected company visits**, the leading format in this group. | Connect interest in the field with exposure to an employer’s operations. |
| **SAP Marketing & Sales career-fair session** | 1 advertisement; **22 of 34 selected career fairs**. | Start with an introductory format before proposing a larger recruitment initiative. |

For Project & Operations, career fairs received even more selections than workshops: **17 of 19**. I recommend the workshop as a focused addition to broader career-fair engagement.

These are recommendations derived from synthetic preferences. Before scheduling an activity, I would replace that input with real student interest, agree the content and participation requirements with the employer, and evaluate the pilot through attendance and feedback.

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

`MAX` preserves the direction-level survey values without adding repeated counts. Event selections describe interest in a format, not willingness to attend an event with a specific company.

</details>

## 12. Future expansion: where students already work

I recommend adding a voluntary survey of employed students and interns. Collecting **study programme, employer, role and employment type** would reveal existing employment connections alongside advertised opportunities.

This would help identify employers that my API sample misses and show which companies appear repeatedly among respondents from a particular programme. The career centre could use those patterns to select contacts for mentoring, programme-specific events or internship initiatives.

I would collect responses without names, publish aggregates and suppress small groups that could identify individuals. Findings would describe participating students rather than the employment distribution of the whole university.

## 13. What I achieved

The project now supports a complete decision process: collect advertisements, identify employers, connect their activity with student interests, and choose a specific outreach proposal.

My main conclusion is that Corvinus should build on its Bosch relationship through more visible, programme-relevant career activities. The analysis provides a reason to prioritise that conversation and concrete formats to take into it.

A career-centre pilot would test the next question: does this approach reduce the time needed to prepare employer outreach and produce activities that students and employers want to repeat?
