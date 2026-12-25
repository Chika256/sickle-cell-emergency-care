# What the NHS England files contain

I checked all 14 yearly releases before building anything. Sickle cell disorder (D57) is in every one, and
none of its figures are hidden.

| Field for D57 | 2012-13 | 2013-14 to 2023-24 | 2024-25 and 2025-26 |
|---|---|---|---|
| Admissions and episodes | Yes | Yes | Yes |
| Emergency, waiting list, planned, other | Yes | Yes | Yes |
| Crisis (D57.0) and without crisis (D57.1) | Yes | Yes | Yes |
| Age bands, mean age, sex | Yes | Yes | Yes |
| Length of stay, bed days, day cases | Yes | Yes | Yes |
| Emergency stays with no night in hospital | No | Yes | Yes |
| Deprivation of the patient's area | No | No | Yes |
| **Ethnic group by diagnosis** | **No** | **No** | **No** |

NHS England does publish ethnic group, but in a separate table that is not split by diagnosis.

## Checks

- Adding up every diagnosis gives the published England total: exactly in 12 of 14 years for episodes and
  admissions, and within 30 in the other two. Emergency admissions are within 186 of about 5.8 million.
- The four-character codes add up to D57 and E84 exactly in every year.
- Six years also have open data files. All 198 figures I compared match the Excel tables.

## Problems found

- **Reversed labels in the 2025-26 open data file.** The four "more deprived" columns between 10% and 50%
  are in the opposite order to the Excel file for the same year. The Excel order also agrees with both
  2024-25 files, so this project uses the Excel files.
- **Rounded averages.** In some years the average stay for D57 is rounded to a whole day, while the crisis
  code D57.0 keeps its decimals. Only the D57.0 average is used.
- **Missing codes in 2018-19.** East Sussex Healthcare removed its diagnosis codes for April to November
  2018. NHS England [did not reissue the tables](https://digital.nhs.uk/data-and-information/publications/statistical/hospital-admitted-patient-care-activity/2018-19).
- **Corrected files.** The 2023-24 diagnosis files were replaced on 3 October 2024 after a column error. This
  project uses the corrected ones.
- **Regular attenders are left out.** NHS England counts ordinary admissions and day cases, but not people
  who attend regularly for a day or a night.
