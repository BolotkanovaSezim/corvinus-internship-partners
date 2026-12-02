# Initial data exploration

These queries were run in Athena on 2 December 2026,
before creating the classification views.

## Results

- JobData: 38 records.
- Jooble: 140 records.
- Total: 178 records.
- Distinct source-prefixed record IDs: 178.
- Missing titles: 0.
- Missing descriptions: 0.
- Missing application URLs: 0.
- Missing advertisers: 13.

## Decisions and limitations

Records with missing advertisers were retained because their
other required fields were present. They cannot yet be attributed
to a named advertiser.

JobData examples included several Hungarian cities, so the dataset
must not be described as containing only Budapest vacancies.

Two Bosch records had the same title but different IDs.
Matching titles alone were not enough to delete either record.

Distinct IDs do not prove that all advertisements represent
different underlying vacancies, especially across the two APIs.

The example query was sorted and limited to 20 rows.
It was an initial inspection, not a representative sample.