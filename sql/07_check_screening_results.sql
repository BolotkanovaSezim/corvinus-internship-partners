SELECT
    source,
    screening_status,
    COUNT(*) AS record_count
FROM career_partners.vacancies_screened
GROUP BY source, screening_status
ORDER BY source, screening_status;