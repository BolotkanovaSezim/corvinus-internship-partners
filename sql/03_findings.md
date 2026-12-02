# Refining job-direction classification

## First classification

The first title-based rules left 51 of 130 candidates
without an identified direction.

We exported these 51 records, including descriptions,
to CSV for inspection.

## Findings and changes

Some relevant Hungarian and English terms were missing:

- Szoftverfejlesztő: software developer.
- Jogász: lawyer.
- Test Automation: software testing.
- People & Organization: HR.

We also added categories for administration, customer support,
events, and project operations.

We did not classify jobs by advertiser name.
A vacancy at a bank is not necessarily a finance role.

We avoided searching entire descriptions for generic keywords.
Company introductions can mention many unrelated departments.

## Updated results

| Direction | Candidate records |
|---|---:|
| it_data | 25 |
| hr | 19 |
| engineering | 16 |
| marketing_sales | 12 |
| logistics | 12 |
| finance | 11 |
| unclassified | 10 |
| customer_support | 7 |
| project_operations | 7 |
| administration | 5 |
| events | 2 |
| business_development | 2 |
| legal_compliance | 2 |

Total: 130 candidates.

A direction was assigned to 120 candidates: 92.3%.
This measures classification coverage, not accuracy.

## Limitations

CASE uses the first matching rule, so mixed roles receive
one primary direction according to rule order.

Ten candidates remained unclassified because the title
did not provide enough evidence under the current rules.

Some OTP titles named regions outside Budapest even though
the location field contained Budapest. Location therefore
requires further verification.

## Reproducing the investigation

The exploration queries read the current view.

After replacing the classification rules, rerunning them
shows the updated results rather than the original 51
unclassified candidates.

The initial and revised rule definitions must therefore
be saved separately to reproduce both stages.