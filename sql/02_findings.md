# Review of the initial career-level classification

These queries were run after creating vacancies_classified
on 2 December 2026.

## Initial results

| Source | Career level | Records |
|---|---|---:|
| JobData | internship | 37 |
| JobData | review | 1 |
| Jooble | internship | 86 |
| Jooble | student | 9 |
| Jooble | entry_level | 4 |
| Jooble | review | 41 |

Total: 178 records.

## Investigation

We exported all 55 records outside the internship category
to CSV and inspected their titles, advertisers and locations.

Examples included:

- A junior accountant position at Forvis Mazars.
- Student accounting and logistics positions.
- KFC restaurant and shift-supervisor positions.
- A cleaning position explicitly advertised for pensioners.
- Project management positions with unclear experience requirements.
- A Citi analyst position restricted to former Citi summer interns.

## Decision

Career level and project relevance are separate attributes.

We retained career_level and added screening_status:

- candidate: an internship, student or entry-level title signal;
  further checks are still required.
- review: insufficient evidence from the title.
- outside_scope: restaurant work identified through KFC,
  pensioner work or cleaning under the prototype's chosen scope.

No records were deleted by this screening.

## Screening results

- candidate: 130.
- review: 38.
- outside_scope: 10.

## Limitations

A candidate label does not confirm eligibility or suitability.

The KFC advertiser rule is broad. It would need refinement
if future data included corporate KFC internships.

These decisions were based on the observed sample.
They are not universal rules for all student employment.