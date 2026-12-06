# Corvinus Career Partners

An AWS data pipeline that combines job advertisements with synthetic
student survey data to support employer partnership planning.

## Business problem

As an international student attending career fairs in Hungary,
I encountered employers whose opportunities were limited to
Hungarian-speaking applicants. This motivated me to explore how
a university career centre could plan more relevant employer contacts
and career events.

The prototype helps the career centre explore potential employers
by career direction and compare the findings with student interests.
It does not verify whether a vacancy accepts international students.

## What the project delivers

- Daily scheduled collection from JobData and Jooble.
- Cleaned vacancy data with validation, deduplication and history.
- SQL rules for career levels, directions and employer identification.
- Integration with a synthetic survey of 250 students.
- Two Power BI report pages:
  - Student career interests and event preferences.
  - Potential employers, advertisements and demand by direction.

Student preferences are synthetic. Employer names are potential
research contacts, not confirmed university partners.
