# Findings

Findings 1 to 5 count hospital stays in England, not people. One person can be admitted several times.
Years are financial years, from April to March. Every figure has sickle cell disorder (ICD-10 code D57)
as the main diagnosis. Finding 6 uses hospital reviews instead. This is a data project, not medical
advice.

## 1. Admissions more than doubled, and most of the rise was planned care

Admissions rose 109%, from 18,972 in 2012-13 to 39,705 in 2025-26. Planned admissions tripled, from 7,800
to 24,507, and make up 81% of the rise. Emergency admissions fell from 59% of the total to 38%.

**Limit:** the files do not say what the planned visits were for. Part of the rise may be better
recording, or regular visits being recorded as day cases, which these tables count, when they were
recorded before as regular attendances, which they do not.

Source: NHS England, Hospital Admitted Patient Care Activity, 2012-13 to 2025-26.

## 2. Emergency admissions are at their highest in 14 years

Emergency admissions rose 35%, from 11,103 to 14,972, or about 41 a day. For all patients they rose 23%.
In 2025-26, 91% of emergency admissions for sickle cell disorder were recorded as a crisis (D57.0). The
average crisis stay rose from 3.4 to 4.3 days, while half of stays still lasted 2 days or less.

**Limit:** the gap with other patients is new. Before 2024-25, emergency admissions for sickle cell
disorder had grown less than for all patients, so two years of data carry this finding.

Source: as above.

## 3. The trend is the opposite of cystic fibrosis

Admissions for cystic fibrosis (E84) fell 61% over the same years. They halved in 2020-21 and did not
recover. That was the first year of the pandemic, and the year the NHS in England began offering the drug
Kaftrio.

**Limit:** this data cannot separate the two causes. The conditions differ, so this compares trends, not
the quality of care.

Sources: as above, and [NHS England, 21 August 2020](https://www.england.nhs.uk/2020/08/landmark-nhs-deal-to-open-up-access-to-life-changing-cystic-fibrosis-drug/).

## 4. Crisis care is mostly for younger people, and care is concentrated in poorer areas

In 2025-26, 72% of crisis care was for people under 40, against 28% for all patients. People living in the
most deprived three-tenths of England received 58% of all sickle cell care, against 32% for all patients.

**Limit:** NHS England counts age and area by episode of care, not by admission. The area pattern partly
reflects where people with sickle cell disorder live. It does not show that deprivation causes admissions.

Source: as above. Area figures exist only for 2024-25 and 2025-26.

## 5. My figures support the published rise, but do not reproduce it

Imperial College London and the NHS Race and Health Observatory reported a 42% rise, from 30,194 admissions
in 2013 to 42,934 in 2022. With the same two codes (D57.0 and D57.1), I found 18,789 in 2013-14 and 29,686
in 2022-23, a rise of 58%.

| Difference | Published study | This project |
|---|---|---|
| Years | Calendar years | Financial years, April to March |
| Regular day and night attenders | Included | Left out by NHS England's yearly tables |
| Data | Patient records | Published totals |

The regular attenders probably explain most of the difference in size. Ending in 2021-22 instead gives 42%,
the same as the study, but that window leaves out most of 2022. I treat the match as a coincidence.

Source: [Sickle cell comparative review to inform policy](https://nhsrho.org/wp-content/uploads/2025/06/SICKLE-CELL-COMPARATIVE-REPORT-.pdf),
June 2025, pages 15, 16 and 36.

## 6. Many hospitals miss the 30-minute standard for pain relief

[NICE guideline CG143](https://www.nice.org.uk/guidance/CG143/chapter/recommendations) says hospitals should
offer pain relief within 30 minutes of arrival. No national figure shows how often this happens, but reviewers
from the UK Forum for Haemoglobin Disorders often quote each hospital's own check. I searched all 28 reports
from their 2023 to 2025 visits and found 31 results that could be compared, from 22 NHS trusts.

- In 16 of the 31, half of patients or fewer got pain relief in time. In 9, it was a quarter or fewer.
- Only 4 were above three-quarters.
- At North Middlesex, adults treated in time rose from 40% to 68% during 2024.
- At Sandwell and West Birmingham, 98% were treated in time at its sickle cell centre, against 38% in its
  emergency department. At Sheffield Children's in 2018 the ward was slower: 47%, against 83%.

**Limit:** these are small local checks done in different ways, so I count them in wide bands and do not rank or
average them. Most have no stated date. Two reports, for Leeds and Newcastle, give the same pair of figures,
which could be a copying error. Leaving either one out does not change the finding.

Source: [UK Forum for Haemoglobin Disorders, peer reviews](https://haemoglobin.org.uk/home/quality/peer-review-2024-25/).
[pain_relief.csv](data/published/pain_relief.csv) gives the report page and wording behind every figure.

## What the care standard does not cover

The NICE guideline is for hospitals and does not set ambulance timings. I found no published figures from recent
years on how quickly ambulance crews give pain relief. The page summarises what 53 people told the
[Sickle Cell Society](https://www.sicklecellsociety.org/wp-content/uploads/2026/06/Sickle-cell-London-Ambulance-Service-report-final.pdf)
about London Ambulance Service in 2024. Those are personal accounts, not a survey.

The admission files also cannot show how many people were admitted, or their ethnic group.
