-- Initial rules used before reviewing unclassified candidates.
-- Running this file restores the initial version of the view.

CREATE OR REPLACE VIEW career_partners.vacancies_enriched AS
SELECT
    *,
    CASE
        WHEN REGEXP_LIKE(
            LOWER(title),
            'business develop|üzletfejleszt'
        ) THEN 'business_development'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'logisti|logiszt|supply chain|procurement|beszerz|beszállít'
        ) THEN 'logistics'

        WHEN REGEXP_LIKE(
            LOWER(title),
            '(^|[^a-z])hr([^a-z]|$)|human resources|recruit|toborz|payroll|bérszám'
        ) THEN 'hr'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'financ|pénzügy|accounting|accountant|könyvel|számvit|controll|audit|treasury|tax|adó'
        ) THEN 'finance'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'market|communication|kommunikáció|social media|sales|értékесít'
        ) THEN 'marketing_sales'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'software|(^|[^a-z])it([^a-z]|$)|data engineer|data scien|data analy|business analy|programoz|frontend|backend|kiber|cyber|informatik'
        ) THEN 'it_data'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'legal|jogi|law|compliance'
        ) THEN 'legal_compliance'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'engineer|mérnök|műszaki|energetik|szimuláció'
        ) THEN 'engineering'

        ELSE 'unclassified'
    END AS job_direction
FROM career_partners.vacancies_screened;