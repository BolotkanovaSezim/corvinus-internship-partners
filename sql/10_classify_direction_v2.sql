-- Updated rules after reviewing 51 unclassified candidates.

CREATE OR REPLACE VIEW career_partners.vacancies_enriched AS
SELECT
    *,
    CASE
        WHEN REGEXP_LIKE(
            LOWER(title),
            'business develop|üzletfejleszt|dealer development'
        ) THEN 'business_development'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'logisti|logiszt|supply chain|procurement|beszerz|beszállít'
        ) THEN 'logistics'

        WHEN REGEXP_LIKE(
            LOWER(title),
            '(^|[^a-z])hr([^a-z]|$)|human resources|people & organization|recruit|toborz|payroll|bérszám'
        ) THEN 'hr'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'financ|pénzügy|accounting|accountant|könyvel|számvit|controll|audit|treasury|tax|adó|hiteltörleszt|jelzálog|trading settlements'
        ) THEN 'finance'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'market|communication|kommunikáció|social media|sales|értékesít'
        ) THEN 'marketing_sales'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'software|szoftver|(^|[^a-z])it([^a-z]|$)|data engineer|data scien|data analy|business analy|programoz|front.?end|back.?end|kiber|cyber|informatik|technology internship|test automation|ai fejleszt'
        ) THEN 'it_data'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'legal|jogi|jogász|law|compliance'
        ) THEN 'legal_compliance'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'engineer|mérnök|műszaki|energetik|szimuláció|sorépítő|épületgépész|építésvezető|technikus|épület.?üzemeltet'
        ) THEN 'engineering'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'rendezvényszervez|event planning|event management'
        ) THEN 'events'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'customer support|customer service|technical support|ügyfélszolgál|vevőtámogat'
        ) THEN 'customer_support'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'projekt|project|management trainee|folyamatfelelős|lean gyakornok'
        ) THEN 'project_operations'

        WHEN REGEXP_LIKE(
            LOWER(title),
            'adminisztr|adminsztr|osztályos asszisztens|business support'
        ) THEN 'administration'

        ELSE 'unclassified'
    END AS job_direction
FROM career_partners.vacancies_screened;