"""Download NHS England's yearly diagnosis files into data/raw.

    python -m ingest.files

A file is downloaded once. Delete it to fetch it again. data/published/sources.csv records each
address, date, licence and checksum. The addresses contain random parts, so they are fixed here. To
add a year, copy the new address from the publication page:
https://digital.nhs.uk/data-and-information/publications/statistical/hospital-admitted-patient-care-activity
"""

import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import requests

RAW = Path("data/raw")
LOG = Path("data/published/sources.csv")
FIELDS = ["file", "url", "downloaded", "licence", "sha256"]
LICENCE = "Open Government Licence v3.0"
HOST = "https://files.digital.nhs.uk/"
OLD = "publicationimport/"

# The Excel tables: one per year, and the source of every figure.
WORKBOOKS = {
    "2012-13": OLD + "pub12xxx/pub12566/hosp-epis-stat-admi-diag-2012-13-tab.xlsx",
    "2013-14": OLD + "pub16xxx/pub16719/hosp-epis-stat-admi-diag-2013-14-tab.xlsx",
    "2014-15": OLD + "pub19xxx/pub19124/hosp-epis-stat-admi-diag-2014-15-tab.xlsx",
    "2015-16": OLD + "pub22xxx/pub22378/hosp-epis-stat-admi-diag-2015-16-tab.xlsx",
    "2016-17": "publication/7/d/hosp-epis-stat-admi-diag-2016-17-tab.xlsx",
    "2017-18": "B2/5CEC8D/hosp-epis-stat-admi-diag-2017-18-tab.xlsx",
    "2018-19": "1C/B2AD9B/hosp-epis-stat-admi-diag-2018-19-tab.xlsx",
    "2019-20": "37/8D9781/hosp-epis-stat-admi-diag-2019-20-tab%20supp.xlsx",
    "2020-21": "5B/AD892C/hosp-epis-stat-admi-diag-2020-21-tab.xlsx",
    "2021-22": "0E/E70963/hosp-epis-stat-admi-diag-2021-22-tab.xlsx",
    "2022-23": "7A/DB1B00/hosp-epis-stat-admi-diag-2022-23-tab_V2.xlsx",
    "2023-24": "A5/5B8474/hosp-epis-stat-admi-diag-2023-24-tab.xlsx",
    "2024-25": "CC/EA025D/hosp-epis-stat-admi-diag-2024-25-tab.xlsx",
    "2025-26": "93/0AF1FC/hosp-epis-stat-admi-diag-imd-2025-26-tab.xlsx",
}
# The same figures as open data, for the years that have it. Used only to check the Excel tables.
OPEN_DATA = {
    "2012-13": "77/E81C5C/hes_apc_national_diagnosis_2012_13.csv",
    "2013-14": "61/E07E65/hes_apc_national_diagnosis_2013_14.csv",
    "2022-23": "C1/BF31FC/hosp-epis-stat-admi-diag-2022-23-data.csv",
    "2023-24": "7B/BCBF63/hosp-epis-stat-admi-diag-2023-24.csv",
    "2024-25": "29/A12D21/hosp-epis-stat-admi-diag-2024-25.csv",
    "2025-26": "8B/C76110/hosp-epis-stat-admi-diag-2025-26.csv",
}


def urls() -> dict[str, str]:
    books = {f"diagnosis_{year}.xlsx": HOST + path for year, path in WORKBOOKS.items()}
    return books | {f"diagnosis_{year}.csv": HOST + path for year, path in OPEN_DATA.items()}


def fetch(url: str) -> bytes:
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
    response.raise_for_status()
    return response.content


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    known = {}
    if LOG.exists():
        with LOG.open(encoding="utf-8", newline="") as file:
            known = {row["file"]: row for row in csv.DictReader(file)}
    wanted = {name: url for name, url in urls().items() if not (RAW / name).exists()}
    with ThreadPoolExecutor(4) as pool:
        for (name, url), body in zip(wanted.items(), pool.map(fetch, wanted.values()), strict=True):
            (RAW / name).write_bytes(body)
            known[name] = {
                "file": name,
                "url": url,
                "downloaded": date.today().isoformat(),
                "licence": LICENCE,
                "sha256": hashlib.sha256(body).hexdigest(),
            }
            print(f"{name}: {len(body):,} bytes")
    with LOG.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(known[name] for name in sorted(known))


if __name__ == "__main__":
    main()
