"""Checks on the pain relief figures read from hospital reviews.

python -m ingest.reviews checks the same figures against the original PDFs.
"""

import re

import pytest

from ingest.build import connect, facts, rows
from ingest.reviews import FIGURES, REVIEWS, missing, read, trust_of

RESULTS = read(FIGURES)
CHARTED = [row for row in RESULTS if row["used"] == "chart"]


def label(row):
    return f"{row['trust']}, {row['patients']}, {row['route']}"


@pytest.mark.parametrize("row", RESULTS, ids=label)
def test_figure_matches_the_quoted_phrase(row):
    numbers = {float(number) for number in re.findall(r"\d+(?:\.\d+)?", row["phrase"])}
    words = {
        ("Newcastle", "Children"): "no patients had received",
        ("Cambridge", "Children"): "All attendances",
        ("London North West", "Adults"): "grossly inaccurate",
    }
    if phrase := words.get((row["trust"], row["patients"])):
        assert phrase in row["phrase"]
    else:
        assert float(row["high"]) in numbers or row["shown"] == "Over 90%"
    assert 0 <= float(row["low"]) <= float(row["high"]) <= 100


def test_every_figure_belongs_to_one_review():
    trusts = [review["trust"] for review in read(REVIEWS)]
    assert len(trusts) == len(set(trusts)) == 28
    assert {trust_of(row["trust"]) for row in RESULTS} <= set(trusts)


def test_each_hospital_and_patient_group_is_charted_once():
    keys = [(row["trust"], row["patients"]) for row in CHARTED]
    assert len(keys) == len(set(keys))


def test_bands_hold_the_whole_result():
    with connect() as con:
        charted = rows(con, "SELECT * FROM pain_relief_bands")
    assert len(charted) == len(CHARTED)
    for row in charted:
        assert 25 * (row["band"] - 1) <= row["low"] <= row["high"] <= 25 * row["band"], row


def test_counts_in_the_text():
    high = [float(row["high"]) for row in CHARTED]
    with connect() as con:
        values = facts(con)
    assert values["audits"] == str(len(high))
    assert values["audits_half"] == str(sum(value <= 50 for value in high))
    assert values["audits_quarter"] == str(sum(value <= 25 for value in high))
    assert values["audits_over_75"] == str(sum(value > 75 for value in high))
    assert sum(row["used"] == "left out" for row in RESULTS) == 4  # "I left out four results"


def test_claims_about_the_checks():
    """The page says most checks have no date and the oldest is from 2018."""
    periods = [row["audit_period"] for row in CHARTED]
    assert periods.count("Not stated") > len(periods) / 2
    assert min(re.findall(r"20\d\d", " ".join(periods))) == "2018"
    improved = next(
        r for r in CHARTED if (r["trust"], r["patients"]) == ("North Middlesex", "Adults")
    )
    assert "40%" in improved["note"] and "2024" in improved["note"]


def test_a_wrong_phrase_is_reported(monkeypatch, tmp_path):
    class Page:
        def extract_text(self):
            return "only 5% of pa\ntients"

    class Reader:
        def __init__(self, path):
            self.pages = [Page()]

    monkeypatch.setattr("ingest.reviews.PdfReader", Reader)
    row = {"trust": "Leeds", "page": "1", "phrase": "5% of patients"}
    assert missing([row], {"Leeds": tmp_path}) == []
    assert missing([row | {"phrase": "50% of patients"}], {"Leeds": tmp_path})
