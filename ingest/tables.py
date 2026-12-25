"""Read the yearly Excel tables and give every year the same column names.

    python -m ingest.tables

Writes to data/published:
  activity.csv         every measure for sickle cell disorder, cystic fibrosis and all patients
  all_codes.csv        episodes and admissions for every diagnosis, to check the totals add up
  open_data_check.csv  the same figures from NHS England's separate open data files
"""

import csv
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import openpyxl

from ingest.files import OPEN_DATA, RAW, WORKBOOKS

PUBLISHED = Path("data/published")
TOTAL = "ALL"
KEPT = re.compile(r"^(ALL|D57(\.\d)?|E84(\.\d)?)$")
CODE = re.compile(r"^[A-Z]\d\d(\.[\dX])?$")

# Headings differ in case and wording between years. These are compared after tidy().
NAMES = {
    "finished consultant episodes": "episodes",
    "admissions": "admissions",
    "finished admission episodes": "admissions",
    "male": "male",
    "female": "female",
    "gender unknown": "gender_unknown",
    "emergency": "emergency",
    "waiting list": "waiting_list",
    "planned": "planned",
    "other admission method": "other_method",
    "other": "other_method",
    "mean time waited": "mean_wait_days",
    "median time waited": "median_wait_days",
    "mean length of stay": "mean_stay_days",
    "median length of stay": "median_stay_days",
    "mean age": "mean_age",
    "day case": "day_cases",
    "fce bed days": "bed_days",
}
# These three headings come after bed days and repeat earlier ones.
ZERO_BED = {
    "emergency": "zero_bed_emergency",
    "elective": "zero_bed_elective",
    "other": "zero_bed_other",
}


def tidy(heading: object) -> str:
    text = re.sub(r"\((FCE|FAE|Days|Years)\)", "", str(heading))
    return re.sub(r"\s+", " ", text).strip().lower()


def measure(heading: str, after_bed_days: bool) -> str:
    if after_bed_days and heading in ZERO_BED:
        return ZERO_BED[heading]
    if age := re.fullmatch(r"age (\d+)(-\d+|\+)?", heading):
        return f"age_{age[1]}{(age[2] or '').replace('-', '_').replace('+', '_plus')}"
    if decile := re.fullmatch(r"(less|more|most) deprived (10%|\d\d-\d\d%)", heading):
        return deprivation_decile(decile[1], decile[2])
    if heading not in NAMES:
        raise ValueError(f"Unknown column heading: {heading!r}")
    return NAMES[heading]


def deprivation_decile(side: str, band: str) -> str:
    """Decile 1 is the most deprived tenth of areas and decile 10 the least."""
    step = {"10%": 1, "10-20%": 2, "20-30%": 3, "30-40%": 4, "40-50%": 5}[band]
    return f"decile_{11 - step if side == 'less' else step}"


def number(cell: object) -> float | None:
    """Blank, '-' and '*' mean that no figure was published. They are never turned into zero."""
    text = "" if cell is None else str(cell).strip()
    return None if text in ("", "-", "*") else float(text)


def read_sheet(rows) -> dict[str, dict[str, float | None]]:
    columns: dict[int, str] = {}
    table: dict[str, dict[str, float | None]] = {}
    for row in rows:
        if not columns:
            if any(tidy(cell) == "finished consultant episodes" for cell in row):
                for position, cell in enumerate(row):
                    if cell is None or not tidy(cell) or tidy(cell).startswith("primary diagnosis"):
                        continue
                    columns[position] = measure(tidy(cell), "bed_days" in columns.values())
            continue
        label = [str(cell).strip() for cell in row[:2] if cell is not None and str(cell).strip()]
        if not label:
            continue
        # Some years put a footnote mark in front of codes that apply to one sex: "‡ C61".
        name = label[0].lstrip("‡ ")
        code = TOTAL if name.lower() == "total" else name
        if code != TOTAL and not CODE.match(code):
            continue
        if code in table:
            raise ValueError(f"{code} appears twice")
        table[code] = {name: number(row[position]) for position, name in columns.items()}
    return table


def read_year(year: str) -> tuple[str, dict[str, dict], dict[str, dict]]:
    book = openpyxl.load_workbook(RAW / f"diagnosis_{year}.xlsx", read_only=True, data_only=True)
    sheets = {}
    for sheet in book:
        if name := re.match(r"primary diagnosis\D*([34]) char", sheet.title.lower()):
            sheets[name[1]] = read_sheet(sheet.iter_rows(values_only=True))
    return year, sheets["3"], sheets["4"]


OPEN_NAMES = {"FCE_SUM": "episodes", "FAE_SUM": "admissions", "FAE_EMERGENCY_SUM": "emergency"}
OLD_OPEN_NAMES = {
    ("FCE", "TotalEpisodes", "Total"): "episodes",
    ("FAE", "TotalAdmissions", "Total"): "admissions",
    ("FAE", "AdmissionMethod", "Emergency"): "emergency",
}


def read_open_data(year: str) -> list[tuple]:
    found = []
    path = RAW / f"diagnosis_{year}.csv"
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as file:
        for row in csv.DictReader(file):
            row = {key.upper(): value for key, value in row.items() if key}
            if "SUMMARYNAME" in row:  # the layout used up to 2013-14
                if not row["SUMMARYNAME"].startswith("DiagnosisPrimary"):
                    continue
                code = row["DIMENSIONCODE"]
                key = (row["ACTIVITYTYPE"], row["MEASURECATEGORY"], row["MEASURESUBCATEGORY"])
                name, value = OLD_OPEN_NAMES.get(key), row["MEASUREVALUE"]
            else:
                if row["CATEGORY"] not in ("DIAG_3_01", "DIAG_4_01"):
                    continue
                code = row.get("CODE") or row["ROW_CODE"]
                name = OPEN_NAMES.get((row.get("MEASURE") or row["ATTRIBUTE"]).upper())
                value = row.get("MEASURE_VALUE") or row.get("VALUE")
            if len(code) == 4:  # one year leaves out the dot
                code = f"{code[:3]}.{code[3]}"
            if name and code != TOTAL and KEPT.match(code):
                found.append((year, code, name, value))
    return sorted(set(found))


def write(name: str, header: list[str], rows: list) -> None:
    with (PUBLISHED / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{name}: {len(rows):,} rows")


def plain(value: float | None) -> str:
    return "" if value is None else f"{value:.10g}"


def main() -> None:
    PUBLISHED.mkdir(parents=True, exist_ok=True)
    activity, codes = [], []
    with ProcessPoolExecutor(4) as pool:
        for year, three, four in pool.map(read_year, WORKBOOKS):
            for code, measures in (three | four).items():
                if KEPT.match(code):
                    activity += [(year, code, name, plain(v)) for name, v in measures.items()]
            for code, measures in three.items():
                row = [plain(measures[name]) for name in ("episodes", "admissions", "emergency")]
                codes.append((year, code, *row))
        checks = [row for rows in pool.map(read_open_data, OPEN_DATA) for row in rows]
    write("activity.csv", ["year", "code", "measure", "value"], activity)
    write("all_codes.csv", ["year", "code", "episodes", "admissions", "emergency"], codes)
    write("open_data_check.csv", ["year", "code", "measure", "value"], checks)


if __name__ == "__main__":
    main()
