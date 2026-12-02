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