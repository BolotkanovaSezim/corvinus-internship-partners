# Synthetic survey generation prompt

The following prompt was used to generate the synthetic survey.
The resulting dataset is saved as `student_career_survey.csv`.

The data is for demonstration and does not represent actual
Corvinus student responses.

## Original prompt

Generate a CSV with 250 synthetic responses to a Corvinus
University career survey. We want to understand students'
career interests and which employer events they would attend.

Include these columns:

response_id
survey_date
study_programme
study_year
programme_language
student_group
knows_english
knows_hungarian
preferred_direction
preferred_opportunity
preferred_location
career_fair
practical_workshop
guest_lecture
company_visit

Use unique IDs from SYN001 to SYN250 and survey dates
in November 2026.

Use these bachelor programmes:
- Applied Economics
- Business and Management
- Business Informatics
- Communication and Media Science
- Data Science in Business
- International Business
- International Relations
- Philosophy, Politics, Economy

Check the official Corvinus website for programme languages
and programme lengths so that study years are valid.
Give me the links separately.

Student group: domestic or international.
Knows English / knows Hungarian: true or false.
These mean simple questions: "Do you know English?"
and "Do you know Hungarian?"

Students should know their programme language.
Domestic students can study in English and know both languages.
Some international students can know Hungarian, but this
should be uncommon.

For preferred direction, choose one:
finance, it_data, hr, marketing_sales, logistics,
business_development, legal_compliance, engineering,
events, project_operations, administration,
customer_support, undecided.

Career interests do not have to match the study programme.

Preferred opportunity: internship or entry_level_job.
Preferred location: budapest or other_cities_hungary.

For each event column, use true or false.
Students can select several events or none.

Make the responses varied, with uneven distributions.
Do not force every career direction to appear or try
to produce a particular conclusion.
Do not include real personal data.

Give me the complete downloadable CSV, a short explanation
of your assumptions, and a summary of the results.
Check that there are 250 rows, no duplicate IDs and no
missing required values.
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
