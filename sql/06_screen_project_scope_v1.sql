CREATE OR REPLACE VIEW career_partners.vacancies_screened AS
SELECT
    *,
    CASE
        WHEN REGEXP_LIKE(
            LOWER(title),
            '(^|[^a-z])kfc([^a-z]|$)|nyugdíjas|takarító'
        )
        OR LOWER(TRIM(COALESCE(advertiser, ''))) = 'kfc'
            THEN 'outside_scope'

        WHEN career_level IN (
            'internship',
            'student',
            'entry_level'
        ) THEN 'candidate'

        ELSE 'review'
    END AS screening_status
FROM career_partners.vacancies_classified;