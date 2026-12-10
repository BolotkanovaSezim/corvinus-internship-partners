-- KPI queries for the Corvinus Career Partners pipeline (Athena, database career_partners).
-- Every KPI is one short query. Run the two setup statements first.
-- Official measurement period starts on 2026-12-10 (first day with the final code and the
-- daily schedule). Use DATE '2026-12-02' instead to see the whole test period.

-- SETUP 1: read the cleaning report that lambda_clean.py writes to S3 after every run.
CREATE EXTERNAL TABLE IF NOT EXISTS career_partners.cleaning_reports (
    processed_at STRING,
    ingestion_id STRING,
    input_records INT,
    accepted_records INT,
    rejected_records INT,
    duplicate_records INT,
    oldest_source_fetched_at STRING,
    newest_source_fetched_at STRING,
    output_key STRING,
    history_key STRING
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
STORED AS TEXTFILE
LOCATION 's3://corvinus-career-partners-sezim-2026/reports/cleaning/';

-- SETUP 2: one row per pipeline run (this is the evidence of repeated execution).
CREATE OR REPLACE VIEW career_partners.kpi_run_history AS
SELECT
    ingestion_id,
    CAST(FROM_ISO8601_TIMESTAMP(processed_at) AS TIMESTAMP) AS processed_ts,
    CAST(FROM_ISO8601_TIMESTAMP(processed_at) AS DATE) AS run_date,
    input_records,
    accepted_records,
    rejected_records,
    duplicate_records,
    ROUND(100.0 * rejected_records / NULLIF(input_records, 0), 2) AS rejected_pct,
    ROUND(100.0 * duplicate_records / NULLIF(input_records, 0), 2) AS duplicate_pct
FROM career_partners.cleaning_reports;

-- All runs:
-- SELECT * FROM career_partners.kpi_run_history ORDER BY processed_ts;

-- K1 Freshness. Target: gap between two runs <= 25 hours.
SELECT processed_ts,
       ROUND(DATE_DIFF('minute',
                       LAG(processed_ts) OVER (ORDER BY processed_ts),
                       processed_ts) / 60.0, 1) AS hours_since_previous_run
FROM career_partners.kpi_run_history
WHERE run_date >= DATE '2026-12-10'
ORDER BY processed_ts;

-- K2 Reliability. Target: >= 95% of days have a run.
SELECT COUNT(DISTINCT run_date) AS days_with_run,
       DATE_DIFF('day', DATE '2026-12-10', CURRENT_DATE) AS days_expected,
       ROUND(100.0 * COUNT(DISTINCT run_date)
             / DATE_DIFF('day', DATE '2026-12-10', CURRENT_DATE), 1) AS reliability_pct
FROM career_partners.kpi_run_history
WHERE run_date >= DATE '2026-12-10'
  AND run_date < CURRENT_DATE;

-- K3a Correctness. Target: 0 duplicate IDs and 0 incomplete records.
SELECT COUNT(*) AS total_records,
       COUNT(*) - COUNT(DISTINCT record_id) AS duplicate_ids,
       SUM(CASE WHEN NULLIF(TRIM(title), '') IS NULL
                  OR NULLIF(TRIM(description_text), '') IS NULL
                  OR NULLIF(TRIM(application_url), '') IS NULL
                THEN 1 ELSE 0 END) AS incomplete_records
FROM career_partners.vacancies;

-- K3b Correctness. Target: rejected records <= 1% of input records.
SELECT SUM(rejected_records) AS rejected,
       SUM(input_records) AS input,
       ROUND(100.0 * SUM(rejected_records) / SUM(input_records), 2) AS rejected_pct
FROM career_partners.kpi_run_history
WHERE run_date >= DATE '2026-12-10';

-- K4a Coverage. Target: >= 90% of candidate ads get a career direction.
SELECT COUNT(*) AS candidates,
       SUM(CASE WHEN job_direction <> 'unclassified' THEN 1 ELSE 0 END) AS classified,
       ROUND(100.0 * SUM(CASE WHEN job_direction <> 'unclassified' THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS classified_pct
FROM career_partners.vacancies_enriched
WHERE screening_status = 'candidate';

-- K4b Coverage. Target: >= 90% of students with a chosen direction have >= 1 employer in it.
SELECT SUM(s.respondents) AS students_with_direction,
       SUM(CASE WHEN c.job_direction IS NOT NULL THEN s.respondents ELSE 0 END) AS students_covered,
       ROUND(100.0 * SUM(CASE WHEN c.job_direction IS NOT NULL THEN s.respondents ELSE 0 END)
             / SUM(s.respondents), 1) AS covered_pct
FROM career_partners.event_interest s
LEFT JOIN (SELECT DISTINCT job_direction
           FROM career_partners.employer_opportunities) c
       ON s.preferred_direction = c.job_direction
WHERE s.preferred_direction <> 'undecided';
