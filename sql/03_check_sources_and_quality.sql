SELECT
    source,
    COUNT(*) AS record_count
FROM career_partners.vacancies
GROUP BY source
ORDER BY source;

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT record_id) AS unique_ids,
    SUM(CASE
        WHEN TRIM(COALESCE(title, '')) = '' THEN 1 ELSE 0
    END) AS missing_titles,
    SUM(CASE
        WHEN TRIM(COALESCE(description_text, '')) = '' THEN 1 ELSE 0
    END) AS missing_descriptions,
    SUM(CASE
        WHEN TRIM(COALESCE(application_url, '')) = '' THEN 1 ELSE 0
    END) AS missing_urls,
    SUM(CASE
        WHEN TRIM(COALESCE(advertiser, '')) = '' THEN 1 ELSE 0
    END) AS missing_advertisers
FROM career_partners.vacancies;

SELECT
    source,
    title,
    advertiser,
    location,
    text_type
FROM career_partners.vacancies
ORDER BY source, advertiser, title
LIMIT 20;