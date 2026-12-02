
SELECT
    job_direction,
    screening_status,
    COUNT(*) AS record_count
FROM career_partners.vacancies_enriched
GROUP BY job_direction, screening_status
ORDER BY job_direction, screening_status;

SELECT
    record_id,
    source,
    title,
    advertiser,
    location,
    career_level,
    description_text
FROM career_partners.vacancies_enriched
WHERE screening_status = 'candidate'
  AND job_direction = 'unclassified'
ORDER BY advertiser, title;