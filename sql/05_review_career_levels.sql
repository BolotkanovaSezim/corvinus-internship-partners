-- Check the results of the initial title-based classification.
SELECT
    source,
    career_level,
    COUNT(*) AS record_count
FROM career_partners.vacancies_classified
GROUP BY source, career_level
ORDER BY source, career_level;

-- Inspect advertisements without an internship label.
SELECT
    source,
    title,
    advertiser,
    location,
    career_level
FROM career_partners.vacancies_classified
WHERE career_level <> 'internship'
ORDER BY career_level, advertiser, title;