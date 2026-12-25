"""Checks on the page, the findings and the README."""

import re
from pathlib import Path

import pytest

from ingest.build import LAST, connect, facts, fill, outputs, rows


@pytest.fixture(scope="module")
def values():
    with connect() as con:
        yield facts(con)


def words(name: str) -> str:
    text = re.sub(r"<[^>]+>", " ", Path(name).read_text(encoding="utf-8"))
    return re.sub(r"\s+", " ", text)


def test_saved_files_are_up_to_date():
    with connect() as con:
        for path, text in outputs(con).items():
            assert path.read_text(encoding="utf-8") == text, f"{path}: run python -m ingest.build"


def test_unknown_placeholder_stops_the_build():
    with pytest.raises(KeyError):
        fill("{{missing}}", {})


def test_claims_made_in_words():
    """The page says these without a number, so nothing else would catch a change."""
    with connect() as con:
        trend = {(r["year"], r["code"]): r for r in rows(con, "SELECT * FROM trend")}
        index = {(r["year"], r["code"]): r for r in rows(con, "SELECT * FROM trend_index")}
        age = rows(con, f"SELECT * FROM age_profile WHERE year = '{LAST}' AND code = 'D57.0'")
    years = sorted({year for year, _ in trend})
    # "the most in these 14 years"
    assert max(years, key=lambda year: trend[year, "D57"]["emergency"]) == LAST
    assert len(years) == 14
    # "before 2024-25, the sickle cell line for emergencies ran below the line for all patients"
    for year in years[1:]:
        gap = index[year, "D57"]["emergency_index"] - index[year, "ALL"]["emergency_index"]
        assert (gap > 0) == (year >= "2024-25"), year
    # "admissions halved in 2020-21 and did not recover"
    before = trend["2019-20", "E84"]["admissions"]
    for year in years[years.index("2020-21") :]:
        assert trend[year, "E84"]["admissions"] < 0.52 * before
    # "Planned admissions tripled"
    assert 2.9 < trend[LAST, "D57"]["elective"] / trend[years[0], "D57"]["elective"] < 3.3
    # "The largest group was people in their twenties"
    assert max(age, key=lambda row: row["share"])["group_start"] == 20


def test_page_carries_the_required_cautions():
    page = words("site/index.html")
    for phrase in (
        "This is a data project, not medical advice",
        "These are hospital stays, not people",
        "may be better recording",
        "does not set ambulance timings",
        "does not compare the quality of care",
        "cannot show admissions for sickle cell disorder by ethnic group",
        "There is no national figure",
        "This is not a league table",
        "does not prove which is better",
        "not a survey",
    ):
        assert phrase in page


@pytest.mark.parametrize("name", ["site/index.html", "FINDINGS.md", "README.md"])
def test_language(name):
    text = words(name).lower()
    assert not re.search(r"sufferer|sickler|suffering from|claims? to be in pain", text)


@pytest.mark.parametrize(
    "name", ["FINDINGS.md", "README.md", "portfolio/sickle-cell-emergency-care.md"]
)
def test_every_figure_quoted_comes_from_the_data(name, values):
    """Any percentage or number with a thousands comma must be one the build calculated."""
    known = {value.strip("%") for value in values.values()}
    text = re.sub(r"https?://\S+", "", words(name))
    quoted = re.findall(r"\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?(?=%)", text)
    assert quoted
    assert not [figure for figure in quoted if figure not in known]
