"""Checks on the published figures. They read data/published, so they run without the downloads."""

import csv
from collections import Counter
from pathlib import Path

import pytest

from ingest.build import connect, rows
from ingest.files import OPEN_DATA, WORKBOOKS, urls
from ingest.tables import plain

PUBLISHED = Path("data/published")
YEARS = list(WORKBOOKS)


@pytest.fixture(scope="module")
def con():
    with connect() as connection:
        yield connection


def read(name: str) -> list[dict]:
    with (PUBLISHED / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_one_row_per_code_per_year():
    keys = Counter((row["year"], row["code"], row["measure"]) for row in read("activity.csv"))
    assert max(keys.values()) == 1
    keys = Counter((row["year"], row["code"]) for row in read("all_codes.csv"))
    assert max(keys.values()) == 1


def test_every_year_has_every_condition(con):
    for code in ("ALL", "D57", "D57.0", "D57.1", "E84"):
        found = [row["year"] for row in rows(con, f"SELECT year FROM yearly WHERE code = '{code}'")]
        assert sorted(found) == YEARS


def test_no_negative_or_missing_counts(con):
    assert not rows(con, "SELECT * FROM activity WHERE value < 0")
    used = "('ALL', 'D57', 'D57.0', 'D57.1', 'E84')"
    assert not rows(con, f"SELECT * FROM activity WHERE value IS NULL AND code IN {used}")


@pytest.mark.parametrize("year", YEARS)
def test_all_codes_add_up_to_the_published_total(year):
    """NHS England hides a few very small numbers, so the sum can differ by a handful."""
    table = [row for row in read("all_codes.csv") if row["year"] == year]
    for measure, allowed in (("episodes", 30), ("admissions", 30), ("emergency", 200)):
        total = next(int(row[measure]) for row in table if row["code"] == "ALL")
        parts = sum(int(row[measure] or 0) for row in table if row["code"] != "ALL")
        assert abs(total - parts) <= allowed, measure


def test_four_character_codes_add_up_to_their_condition(con):
    query = """
        SELECT parent.year, parent.code, max(parent.admissions) - sum(part.admissions) AS gap
        FROM yearly parent
        JOIN yearly part ON part.year = parent.year AND part.code LIKE parent.code || '.%'
        WHERE parent.code IN ('D57', 'E84')
        GROUP BY ALL"""
    gaps = rows(con, query)
    assert len(gaps) == 2 * len(YEARS)
    assert all(row["gap"] == 0 for row in gaps)


def test_admission_types_add_up(con):
    wrong = "admissions <> emergency + waiting_list + planned + other_method"
    codes = "code IN ('ALL', 'D57', 'D57.0', 'E84')"
    assert not rows(con, f"SELECT * FROM yearly WHERE {codes} AND {wrong}")


def test_excel_tables_match_the_open_data_files():
    ours = {(r["year"], r["code"], r["measure"]): r["value"] for r in read("activity.csv")}
    checks = read("open_data_check.csv")
    assert {row["year"] for row in checks} == set(OPEN_DATA)
    for row in checks:
        key = (row["year"], row["code"], row["measure"])
        assert ours[key] == plain(float(row["value"])), key


def test_figures_read_by_eye_from_the_published_tables(con):
    query = "SELECT year, code, admissions, emergency FROM yearly WHERE code IN ('D57', 'E84')"
    found = {(r["year"], r["code"]): (r["admissions"], r["emergency"]) for r in rows(con, query)}
    assert found["2012-13", "D57"] == (18_972, 11_103)
    assert found["2019-20", "D57"] == (27_924, 11_807)
    assert found["2025-26", "D57"] == (39_705, 14_972)
    assert found["2025-26", "E84"] == (5_464, 1_311)


def test_shares_and_index(con):
    for view in ("age_profile", "deprivation"):
        totals = rows(con, f"SELECT sum(share) AS total FROM {view} GROUP BY year, code")
        assert all(row["total"] == pytest.approx(1) for row in totals)
    first = rows(con, "SELECT * FROM trend_index WHERE year = '2012-13'")
    assert {row["admissions_index"] for row in first} == {100}


def test_every_download_is_recorded():
    recorded = {row["file"]: row["url"] for row in read("sources.csv")}
    assert recorded == urls()
