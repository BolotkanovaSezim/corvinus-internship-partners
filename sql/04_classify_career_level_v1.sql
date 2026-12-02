CREATE OR REPLACE VIEW career_partners.vacancies_classified AS
SELECT
    *,
    CASE
        WHEN REGEXP_LIKE(
            LOWER(title),
            '(^|[^a-z])intern(ship)?([^a-z]|$)|gyakornok|trainee|szakmai gyakorlat'
        ) THEN 'internship'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'student|diák'
        ) THEN 'student'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'junior|graduate|entry.level'
        ) THEN 'entry_level'

        ELSE 'review'
    END AS career_level
FROM career_partners.vacancies;