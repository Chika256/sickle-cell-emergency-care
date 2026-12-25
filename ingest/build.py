"""Calculate every figure in DuckDB, then write the chart data and the page.

    python -m ingest.build

Every number in the page text comes from facts() through a {{name}} placeholder in
page/story.html, so the words and the charts cannot disagree.
"""

import json
import re
from pathlib import Path

import duckdb

FIRST, LAST = "2012-13", "2025-26"
# Imperial College London and NHS Race and Health Observatory, June 2025, pages 15, 16 and 36.
STUDY = {"first": 30_194, "last": 42_934}
# Sickle Cell Society, July 2024, pages 4, 5 and 17 as printed.
AMBULANCE = {"calls": 5_700, "people": 53, "target_minutes": 18}
ED = "Emergency department"
SITE = Path("site")


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for script in sorted(Path("sql").glob("*.sql")):
        con.execute(script.read_text(encoding="utf-8"))
    return con


def rows(con: duckdb.DuckDBPyConnection, query: str) -> list[dict]:
    result = con.execute(query)
    names = [column[0] for column in result.description]
    return [dict(zip(names, row, strict=True)) for row in result.fetchall()]


def chart_data(con: duckdb.DuckDBPyConnection) -> dict:
    return {
        "trend": rows(
            con,
            """SELECT year, code, admissions, emergency, elective, other_method, day_cases
            FROM trend WHERE code IN ('D57', 'D57.0') ORDER BY code, year""",
        ),
        "index": rows(
            con,
            """SELECT i.year, i.code, admissions, emergency,
                round(admissions_index, 1) AS admissions_index,
                round(emergency_index, 1) AS emergency_index
            FROM trend_index i JOIN yearly USING (year, code) ORDER BY i.code, i.year""",
        ),
        "age": rows(
            con,
            f"""SELECT code, age_group, episodes, round(share, 4) AS share
            FROM age_profile WHERE year = '{LAST}' AND code IN ('ALL', 'D57.0')
            ORDER BY code, group_start""",
        ),
        "deprivation": rows(
            con,
            f"""SELECT code, decile, episodes, round(share, 4) AS share
            FROM deprivation WHERE year = '{LAST}' ORDER BY code, decile""",
        ),
        "audits": rows(
            con,
            """SELECT trust, patients, shown, band, audit_period AS period,
                coalesce(note, '') AS note, url || '#page=' || page AS source
            FROM pain_relief_bands ORDER BY patients, band, high, trust""",
        ),
    }


def percent(new: float, old: float) -> str:
    return f"{100 * (new / old - 1):.0f}%"


def facts(con: duckdb.DuckDBPyConnection) -> dict[str, str]:
    year = {(row["year"], row["code"]): row for row in rows(con, "SELECT * FROM trend")}
    first, last = year[FIRST, "D57"], year[LAST, "D57"]
    crisis_first, crisis_last = year[FIRST, "D57.0"], year[LAST, "D57.0"]
    all_first, all_last = year[FIRST, "ALL"], year[LAST, "ALL"]
    cf_first, cf_last = year[FIRST, "E84"], year[LAST, "E84"]
    study = {row["year"]: row["admissions"] for row in rows(con, "SELECT * FROM study_codes")}
    age = {
        (row["year"], row["code"], row["group_start"]): row["share"]
        for row in rows(con, "SELECT * FROM age_profile")
    }
    under_40 = {
        code: sum(age[LAST, code, start] for start in (0, 10, 20, 30)) for code in ("ALL", "D57.0")
    }
    deprived = {
        row["code"]: row["share"]
        for row in rows(
            con,
            f"""SELECT code, sum(share) AS share FROM deprivation
            WHERE year = '{LAST}' AND decile <= 3 GROUP BY code""",
        )
    }
    mean_age = {
        row["code"]: row["mean_age"]
        for row in rows(con, f"SELECT code, mean_age FROM yearly WHERE year = '{LAST}'")
    }
    audits = rows(con, "SELECT trust_name, high, low, band FROM pain_relief_bands")
    route = {
        (row["trust"], row["patients"], row["route"]): row["shown"]
        for row in rows(con, "SELECT * FROM pain_relief")
    }
    reviews = rows(con, "SELECT * FROM reviews")
    rise = last["admissions"] - first["admissions"]
    count = "{:,.0f}".format
    return {
        "admissions_first": count(first["admissions"]),
        "admissions_last": count(last["admissions"]),
        "admissions_change": percent(last["admissions"], first["admissions"]),
        "emergency_first": count(first["emergency"]),
        "emergency_last": count(last["emergency"]),
        "emergency_change": percent(last["emergency"], first["emergency"]),
        "emergency_per_day": f"{last['emergency'] / 365:.0f}",
        "elective_first": count(first["elective"]),
        "elective_last": count(last["elective"]),
        "elective_times": f"{last['elective'] / first['elective']:.1f}",
        "elective_share_of_rise": f"{100 * (last['elective'] - first['elective']) / rise:.0f}%",
        "emergency_share_first": f"{100 * first['emergency_share']:.0f}%",
        "emergency_share_last": f"{100 * last['emergency_share']:.0f}%",
        "crisis_emergency_first": count(crisis_first["emergency"]),
        "crisis_emergency_last": count(crisis_last["emergency"]),
        "crisis_emergency_change": percent(crisis_last["emergency"], crisis_first["emergency"]),
        "crisis_share_of_emergency": f"{100 * crisis_last['emergency'] / last['emergency']:.0f}%",
        "crisis_mean_stay_first": f"{crisis_first['mean_stay_days']:.1f}",
        "crisis_mean_stay_last": f"{crisis_last['mean_stay_days']:.1f}",
        "crisis_median_stay_last": f"{crisis_last['median_stay_days']:.0f}",
        "all_change": percent(all_last["admissions"], all_first["admissions"]),
        "all_emergency_change": percent(all_last["emergency"], all_first["emergency"]),
        "cf_fall": percent(cf_last["admissions"], cf_first["admissions"]).lstrip("-"),
        "cf_emergency_fall": percent(cf_last["emergency"], cf_first["emergency"]).lstrip("-"),
        "study_first": count(STUDY["first"]),
        "study_last": count(STUDY["last"]),
        "study_change": percent(STUDY["last"], STUDY["first"]),
        "mine_2013": count(study["2013-14"]),
        "mine_2021": count(study["2021-22"]),
        "mine_2022": count(study["2022-23"]),
        "mine_change_2021": percent(study["2021-22"], study["2013-14"]),
        "mine_change_2022": percent(study["2022-23"], study["2013-14"]),
        "gap_2013": count(round(STUDY["first"] - study["2013-14"], -2)),
        "gap_2022": count(round(STUDY["last"] - study["2022-23"], -2)),
        "crisis_under_40": f"{100 * under_40['D57.0']:.0f}%",
        "all_under_40": f"{100 * under_40['ALL']:.0f}%",
        "crisis_twenties": f"{100 * age[LAST, 'D57.0', 20]:.0f}%",
        "crisis_mean_age": f"{mean_age['D57.0']:.0f}",
        "all_mean_age": f"{mean_age['ALL']:.0f}",
        "deprived_share": f"{100 * deprived['D57']:.0f}%",
        "deprived_share_all": f"{100 * deprived['ALL']:.0f}%",
        "reviews": str(len(reviews)),
        "audits": str(len(audits)),
        "audit_trusts": str(len({row["trust_name"] for row in audits})),
        "audits_quarter": str(sum(row["band"] == 1 for row in audits)),
        "audits_half": str(sum(row["band"] <= 2 for row in audits)),
        "audits_over_75": str(sum(row["band"] == 4 for row in audits)),
        "improved_from": "40%",  # North Middlesex, January to March 2024, same page as below
        "improved_to": route["North Middlesex", "Adults", ED],
        "sandwell_direct": route["Sandwell and West Birmingham", "Adults", "Sickle cell centre"],
        "sandwell_ed": route["Sandwell and West Birmingham", "Adults", ED],
        "imperial_direct": route["Imperial College Healthcare", "Adults", "Direct-access unit"],
        "imperial_ed": route["Imperial College Healthcare", "Adults", ED],
        "sheffield_ward": route["Sheffield Children's", "Children", "Ward"],
        "sheffield_ed": route["Sheffield Children's", "Children", ED],
        "ambulance_calls": count(AMBULANCE["calls"]),
        "ambulance_people": str(AMBULANCE["people"]),
        "ambulance_target": str(AMBULANCE["target_minutes"]),
    }


def fill(template: str, values: dict[str, str]) -> str:
    """Replace each {{name}}. An unknown name stops the build."""
    return re.sub(r"\{\{(\w+)\}\}", lambda match: values[match[1]], template)


def keep_years_together(page: str) -> str:
    """Use a hyphen that does not wrap, so 2025-26 never splits across two lines."""
    return re.sub(r"\b(20\d\d)-(\d\d)\b", "\\1\u2011\\2", page)


def outputs(con: duckdb.DuckDBPyConnection) -> dict[Path, str]:
    values = facts(con)
    template = Path("page/story.html").read_text(encoding="utf-8")
    data = json.dumps(chart_data(con), separators=(",", ":"))
    return {
        Path("data/published/facts.json"): json.dumps(values, indent=2) + "\n",
        SITE / "data.js": f"window.STORY = {data};\n",
        SITE / "index.html": keep_years_together(fill(template, values)),
    }


def main() -> None:
    with connect() as con:
        for path, text in outputs(con).items():
            path.write_text(text, encoding="utf-8", newline="\n")
            print(path)


if __name__ == "__main__":
    main()
