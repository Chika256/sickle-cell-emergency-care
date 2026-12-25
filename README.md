# Sickle cell emergency care in England

A short data story on how hospital admissions for sickle cell disorder have changed, and how often people get
pain relief on time.

**[Read the story](https://chika256.github.io/sickle-cell-emergency-care/)** (about six minutes)

![A line chart of planned and emergency admissions for sickle cell disorder, 2012-13 to 2025-26, beside notes on how to read it](docs/story.png)

> This is a data project, not medical advice. The figures count hospital stays, not people, and part of the
> rise may be better recording.

## Key findings

- **Admissions rose 109%,** from 18,972 in 2012-13 to 39,705 in 2025-26. Planned care made up 81% of the rise.
- **Emergency admissions rose 35%,** to 14,972. For all patients they rose 23%.
- **Crisis care is mostly for younger people:** 72% was for people under 40, against 28% for all patients.
- **Many hospitals miss the standard of pain relief within 30 minutes.** In 16 of 31 hospital checks, half of
  patients or fewer got it in time. I collected these from 28 published hospital reviews.

[FINDINGS.md](FINDINGS.md) gives the limits of each finding, and explains why my figures differ from the
published 42% rise.

## How it works

1. **Download** (`ingest/files.py`): fetches 14 years of NHS England files and records each address, date,
   licence and checksum in [sources.csv](data/published/sources.csv).
2. **Standardise** (`ingest/tables.py`): reads the Excel tables and gives every year the same column names.
3. **Calculate** (`sql/`): DuckDB views work out the trends, indexes and shares.
4. **Collect the pain relief results** (`ingest/reviews.py`): I read these from the hospital reviews by hand. The
   script downloads all 28 reports and checks that each figure's wording is on the page I recorded.
5. **Tell the story** (`page/`, `site/`): a static page with Observable Plot charts. Every number in the page
   text is filled in from the SQL results.

The tests check that every diagnosis adds up to the published England totals, and that every figure quoted
here and in the findings comes from the data. [docs/data_check.md](docs/data_check.md) lists what each file
contains and the problems I found, including reversed labels in one official file.

## Run it

```
pip install -r requirements-dev.txt
python -m ingest.build
pytest
python -m http.server --directory site
```

Then open http://localhost:8000. This uses the small files in `data/published/`. To rebuild those from the
original sources, first run:

```
python -m ingest.files
python -m ingest.tables
python -m ingest.reviews
```

## Data

| Source | Licence | Used for |
|---|---|---|
| [Hospital Admitted Patient Care Activity](https://digital.nhs.uk/data-and-information/publications/statistical/hospital-admitted-patient-care-activity), NHS England, 2012-13 to 2025-26 | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | Every admission figure |
| [NICE guideline CG143](https://www.nice.org.uk/guidance/CG143/chapter/recommendations) | Summarised and linked | The care standard |
| [Sickle cell comparative review to inform policy](https://nhsrho.org/wp-content/uploads/2025/06/SICKLE-CELL-COMPARATIVE-REPORT-.pdf), Imperial College London and NHS Race and Health Observatory, June 2025 | Cited and linked | The published 42% rise |
| [Peer reviews 2023 to 2025](https://haemoglobin.org.uk/home/quality/peer-review-2024-25/), UK Forum for Haemoglobin Disorders | Figures and short phrases cited and linked. The reports are not copied here | Pain relief within 30 minutes |
| [Patients' experiences of the London Ambulance Service](https://www.sicklecellsociety.org/wp-content/uploads/2026/06/Sickle-cell-London-Ambulance-Service-report-final.pdf), Sickle Cell Society, July 2024 | Summarised and linked | Care before hospital |

The data was downloaded on 25 December 2026. The NHS England files do not split any
diagnosis by ethnic group.

## Stack

Python, SQL, DuckDB, Observable Plot, pytest, Ruff, GitHub Actions and GitHub Pages. The code is under the MIT
licence. Observable Plot and D3 are included under the ISC licence.

## What I would do next

- Ask NHS England for counts of people as well as admissions, and for regular attenders, to test how much of
  the rise is a change in recording.
- Ask ambulance services for response times and pain relief on sickle cell calls, through freedom of information
  requests.
- Ask people with sickle cell disorder and ambulance staff what the story gets wrong or leaves out.
