SELECT
    job_direction,
    COUNT(*) AS candidate_records
FROM career_partners.vacancies_enriched
WHERE screening_status = 'candidate'
GROUP BY job_direction
ORDER BY candidate_records DESC;