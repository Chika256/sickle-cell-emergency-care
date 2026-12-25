"""Checks on reading the Excel layouts, which change between years."""

import pytest

from ingest.tables import measure, number, read_sheet, tidy


def test_headings_from_different_years_get_the_same_name():
    for heading in ("Admissions", "Finished Admission Episodes"):
        assert measure(tidy(heading), False) == "admissions"
    for heading in ("Emergency", "Emergency \n(FAE)"):
        assert measure(tidy(heading), False) == "emergency"
    assert measure(tidy("Emergency \n(FAE)"), True) == "zero_bed_emergency"
    assert measure(tidy("Age 90+ \n(FCE)"), False) == "age_90_plus"
    assert measure(tidy("Age 10-14"), False) == "age_10_14"


def test_deprivation_runs_from_most_to_least():
    assert measure("most deprived 10%", True) == "decile_1"
    assert measure("more deprived 40-50%", True) == "decile_5"
    assert measure("less deprived 40-50%", True) == "decile_6"
    assert measure("less deprived 10%", True) == "decile_10"


def test_unknown_heading_stops_the_run():
    with pytest.raises(ValueError, match="Unknown"):
        measure("something new", False)


def test_hidden_values_are_not_zero():
    assert [number(cell) for cell in ("-", "*", "", None, 0, "12")] == [None] * 4 + [0, 12]


def test_sheet_with_footnote_marks_and_empty_columns():
    sheet = [
        ("Title",),
        (
            "Primary diagnosis: 3 character code",
            None,
            "",
            "Finished consultant episodes",
            "Admissions",
        ),
        ("Total", None, "", 30, 20),
        ("‡ C61", "Prostate", "", 10, 8),
        ("D57", "Sickle-cell disorders", "", 20, 12),
        ("Source: NHS England", None, None, None, None),
    ]
    assert read_sheet(sheet) == {
        "ALL": {"episodes": 30, "admissions": 20},
        "C61": {"episodes": 10, "admissions": 8},
        "D57": {"episodes": 20, "admissions": 12},
    }


def test_repeated_code_stops_the_run():
    heading = ("Primary diagnosis", "Finished consultant episodes", "Admissions")
    with pytest.raises(ValueError, match="twice"):
        read_sheet([heading, ("D57", 1, 1), ("D57", 1, 1)])
