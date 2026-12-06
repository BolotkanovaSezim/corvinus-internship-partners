-- Corvinus Career Partners: final setup and dashboard exports.
-- Run one statement at a time in Athena (engine v3).
-- Requires the raw survey CSV and cleaned vacancy JSONL in S3.
-- Views are live; downloaded CSVs and Power BI imports are manual snapshots.

CREATE DATABASE IF NOT EXISTS career_partners;

-- 1. Read the current cleaned vacancies and the synthetic survey.
CREATE EXTERNAL TABLE IF NOT EXISTS career_partners.vacancies (
    record_id STRING,
    source STRING,
    title STRING,
    advertiser STRING,
    location STRING,
    description_text STRING,
    text_type STRING,
    application_url STRING,
    source_fetched_at STRING,
    source_key STRING,
    response_incomplete BOOLEAN
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
STORED AS TEXTFILE
LOCATION 's3://corvinus-career-partners-sezim-2026/cleaned/vacancies/current/';

CREATE EXTERNAL TABLE IF NOT EXISTS career_partners.student_survey (
    response_id STRING,
    survey_date STRING,
    study_programme STRING,
    study_year STRING,
    programme_language STRING,
    student_group STRING,
    knows_english STRING,
    knows_hungarian STRING,
    preferred_direction STRING,
    preferred_opportunity STRING,
    preferred_location STRING,
    career_fair STRING,
    practical_workshop STRING,
    guest_lecture STRING,
    company_visit STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES ('separatorChar'=',', 'quoteChar'='"')
STORED AS TEXTFILE
LOCATION 's3://corvinus-career-partners-sezim-2026/raw/internal/student_survey/'
TBLPROPERTIES ('skip.header.line.count'='1');

-- 2. Classify vacancies. The first matching rule wins.
-- These are title-based screening rules, not verified eligibility criteria.
CREATE OR REPLACE VIEW career_partners.vacancies_enriched AS
WITH classified AS (
    SELECT *,
        CASE
            WHEN REGEXP_LIKE(LOWER(title), '(^|[^a-z])intern(ship)?([^a-z]|$)|gyakornok|trainee|szakmai gyakorlat') THEN 'internship'
            WHEN REGEXP_LIKE(LOWER(title), 'student|diák') THEN 'student'
            WHEN REGEXP_LIKE(LOWER(title), 'junior|graduate|entry.level') THEN 'entry_level'
            ELSE 'review'
        END AS career_level
    FROM career_partners.vacancies
)
SELECT *,
    CASE
        WHEN REGEXP_LIKE(LOWER(title), '(^|[^a-z])kfc([^a-z]|$)|nyugdíjas|takarító')
            OR LOWER(TRIM(COALESCE(advertiser, ''))) = 'kfc' THEN 'outside_scope'
        WHEN career_level IN ('internship', 'student', 'entry_level') THEN 'candidate'
        ELSE 'review'
    END AS screening_status,
    CASE
        WHEN REGEXP_LIKE(LOWER(title), 'business develop|üzletfejleszt|dealer development') THEN 'business_development'
        WHEN REGEXP_LIKE(LOWER(title), 'logisti|logiszt|supply chain|procurement|beszerz|beszállít') THEN 'logistics'
        WHEN REGEXP_LIKE(LOWER(title), '(^|[^a-z])hr([^a-z]|$)|human resources|people & organization|recruit|toborz|payroll|bérszám') THEN 'hr'
        WHEN REGEXP_LIKE(LOWER(title), 'financ|pénzügy|accounting|accountant|könyvel|számvit|controll|audit|treasury|tax|adó|hiteltörleszt|jelzálog|trading settlements') THEN 'finance'
        WHEN REGEXP_LIKE(LOWER(title), 'market|communication|kommunikáció|social media|sales|értékesít') THEN 'marketing_sales'
        WHEN REGEXP_LIKE(LOWER(title), 'software|szoftver|(^|[^a-z])it([^a-z]|$)|data engineer|data scien|data analy|business analy|programoz|front.?end|back.?end|kiber|cyber|informatik|technology internship|test automation|ai fejleszt') THEN 'it_data'
        WHEN REGEXP_LIKE(LOWER(title), 'legal|jogi|jogász|law|compliance') THEN 'legal_compliance'
        WHEN REGEXP_LIKE(LOWER(title), 'engineer|mérnök|műszaki|energetik|szimuláció|sorépítő|épületgépész|építésvezető|technikus|épület.?üzemeltet') THEN 'engineering'
        WHEN REGEXP_LIKE(LOWER(title), 'rendezvényszervez|event planning|event management') THEN 'events'
        WHEN REGEXP_LIKE(LOWER(title), 'customer support|customer service|technical support|ügyfélszolgál|vevőtámogat') THEN 'customer_support'
        WHEN REGEXP_LIKE(LOWER(title), 'projekt|project|management trainee|folyamatfelelős|lean gyakornok') THEN 'project_operations'
        WHEN REGEXP_LIKE(LOWER(title), 'adminisztr|adminsztr|osztályos asszisztens|business support') THEN 'administration'
        ELSE 'unclassified'
    END AS job_direction
FROM classified;

-- 3. Aggregate synthetic student demand and event preferences.
CREATE OR REPLACE VIEW career_partners.event_interest AS
SELECT preferred_direction,
    COUNT(*) AS respondents,
    SUM(CASE WHEN career_fair = 'true' THEN 1 ELSE 0 END) AS career_fair_interest,
    SUM(CASE WHEN practical_workshop = 'true' THEN 1 ELSE 0 END) AS workshop_interest,
    SUM(CASE WHEN guest_lecture = 'true' THEN 1 ELSE 0 END) AS guest_lecture_interest,
    SUM(CASE WHEN company_visit = 'true' THEN 1 ELSE 0 END) AS company_visit_interest
FROM career_partners.student_survey
GROUP BY preferred_direction;

-- 4. Resolve employer names and count advertisements.
-- Explicit phrases identify clients of known agencies; other names are source-reported.
-- Review these sample-specific phrases when the data changes.
CREATE OR REPLACE VIEW career_partners.employer_opportunities AS
WITH rules (agency, phrase, employer) AS (
    VALUES
        ('prodiak', 'ibm-nél', 'IBM'),
        ('prodiak', 'bp csapatának', 'BP'),
        ('prodiak', 'knorr-bremse számára keresünk', 'Knorr-Bremse'),
        ('mads iskolaszövetkezet', ' - eaton', 'Eaton'),
        ('mads iskolaszövetkezet', ' - festo', 'Festo'),
        ('mads iskolaszövetkezet', 'douglas-nél', 'Douglas'),
        ('mind-diák szövetkezet', 'a huawei technologies hungary', 'Huawei'),
        ('mind-diák szövetkezet', 'the kuka business service center', 'KUKA'),
        ('mind-diák szövetkezet', 'a metlife magyarországi', 'MetLife'),
        ('mind-diák szövetkezet', 'csatlakozz a foodautonomy csapatához', 'FoodAutonomy'),
        ('mind-diák szövetkezet', 'a food autonomy egy', 'FoodAutonomy'),
        ('mind-diák szövetkezet', 'a kühne + nagel kft.', 'Kühne + Nagel'),
        ('mind-diák szövetkezet', 'a woco ipartech', 'Woco'),
        ('mind-diák szövetkezet', 'a borsodi sörgyár kft.', 'Borsodi Sörgyár'),
        ('mind-diák szövetkezet', 'a swiss medical services kft.', 'Swiss Medical Services'),
        ('műisz iskolaszövetkezet', 'vár téged a knorr-bremse csapata', 'Knorr-Bremse'),
        ('műisz iskolaszövetkezet', 'csatlakozz a lat nitrogen csapatához', 'LAT Nitrogen'),
        ('műisz iskolaszövetkezet', 'az alfaped kft.', 'AlfaPed'),
        ('műisz iskolaszövetkezet', 'az adóstop 2000 kft.', 'Adóstop 2000')
), resolved AS (
    SELECT v.*,
        CASE
            WHEN r.employer IS NOT NULL THEN r.employer
            WHEN LOWER(TRIM(v.advertiser)) IN (
                'prodiak', 'mind-diák szövetkezet', 'mads iskolaszövetkezet',
                'mads work kft.', 'műisz iskolaszövetkezet', 'trenkwalder kft'
            ) THEN NULL
            ELSE NULLIF(TRIM(v.advertiser), '')
        END AS employer_name,
        CASE WHEN r.employer IS NOT NULL THEN 'named_in_advertisement'
            ELSE 'reported_by_source' END AS identification_basis
    FROM career_partners.vacancies_enriched v
    LEFT JOIN rules r ON LOWER(TRIM(v.advertiser)) = r.agency
        AND (LOWER(v.title) LIKE CONCAT('%', r.phrase, '%')
            OR LOWER(v.description_text) LIKE CONCAT('%', r.phrase, '%'))
), employer_ads AS (
    SELECT LOWER(employer_name) AS employer, job_direction,
        identification_basis, COUNT(*) AS advertisement_count
    FROM resolved
    WHERE screening_status = 'candidate'
        AND job_direction <> 'unclassified' AND employer_name IS NOT NULL
    GROUP BY 1, 2, 3
)
SELECT a.employer, a.job_direction, a.identification_basis,
    e.respondents AS interested_students, a.advertisement_count
FROM employer_ads a
JOIN career_partners.event_interest e ON a.job_direction = e.preferred_direction;

-- 5. Combine employer opportunities with event preferences.
-- Student counts repeat across employers: never SUM them across this view.
CREATE OR REPLACE VIEW career_partners.employer_engagement_overview AS
SELECT o.employer, o.job_direction, o.identification_basis,
    o.advertisement_count, e.respondents AS interested_students,
    e.career_fair_interest, e.workshop_interest,
    e.guest_lecture_interest, e.company_visit_interest
FROM career_partners.employer_opportunities o
JOIN career_partners.event_interest e ON o.job_direction = e.preferred_direction;

-- 6. Dashboard exports: run and download each result separately.
-- student_demand.csv
SELECT * FROM career_partners.event_interest
ORDER BY respondents DESC;

-- employer_engagement.csv
SELECT * FROM career_partners.employer_engagement_overview
ORDER BY interested_students DESC, advertisement_count DESC;

-- direction_overview.csv (includes directions with no identified employers).
SELECT s.preferred_direction, s.respondents,
    COUNT(DISTINCT e.employer) AS employer_names,
    COALESCE(SUM(e.advertisement_count), 0) AS advertisements
FROM career_partners.event_interest s
LEFT JOIN career_partners.employer_opportunities e
    ON s.preferred_direction = e.job_direction
GROUP BY s.preferred_direction, s.respondents
ORDER BY s.respondents DESC;

-- 7. Quality and freshness checks; these are not business impact measures.
SELECT COUNT(*) AS total_records,
    COUNT(DISTINCT record_id) AS unique_ids,
    SUM(CASE WHEN NULLIF(TRIM(record_id), '') IS NULL
        OR NULLIF(TRIM(title), '') IS NULL
        OR NULLIF(TRIM(description_text), '') IS NULL
        OR NULLIF(TRIM(application_url), '') IS NULL
        THEN 1 ELSE 0 END) AS records_missing_required_fields
FROM career_partners.vacancies;

SELECT
    (SELECT COUNT(*) FROM career_partners.student_survey) AS survey_responses,
    (SELECT SUM(respondents) FROM career_partners.event_interest) AS responses_in_overview,
    (SELECT COUNT(DISTINCT preferred_direction) FROM career_partners.student_survey) AS survey_directions,
    (SELECT COUNT(*) FROM career_partners.event_interest) AS overview_directions;

-- Design target: daily ingestion plus a one-hour buffer (25 hours).
-- This measures ingestion age, not whether an advertisement is still open.
SELECT source, MAX(source_fetched_at) AS latest_fetch,
    ROUND(DATE_DIFF('second', MIN(FROM_ISO8601_TIMESTAMP(source_fetched_at)),
        CURRENT_TIMESTAMP) / 3600.0, 2) AS oldest_fetch_age_hours,
    CASE WHEN DATE_DIFF('second', MIN(FROM_ISO8601_TIMESTAMP(source_fetched_at)),
        CURRENT_TIMESTAMP) BETWEEN 0 AND 90000 THEN 'PASS' ELSE 'FAIL' END AS freshness_status
FROM career_partners.vacancies
GROUP BY source
ORDER BY source;
