"""Fail if any headline number in the README differs from what the code wrote."""
import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text()
S = json.loads((ROOT / "results" / "summary.json").read_text())
E = json.loads((ROOT / "results" / "eval.json").read_text())
CATS = {r["category"]: r for r in csv.DictReader(open(ROOT / "results" / "by_category.csv"))}


def table_value(label):
    m = re.search(r"^\| " + re.escape(label) + r" \| ([^|]+) \|", README, re.M)
    assert m, f"README row missing: {label}"
    return m.group(1).strip()


def usd(x):
    return f"${int(round(float(x))):,}"


def test_headline_table():
    expect = {
        "Firm fine cases": str(S["firm_fine_cases"]),
        "Total fines": usd(S["total_fines_usd"]),
        "Median fine": usd(S["median_fine_usd"]),
        "Trading-data cases (primary)": f'{S["bucket_cases_primary"]} ({S["bucket_case_share_pct"]}%)',
        "Trading-data fines (primary)": f'{usd(S["bucket_fines_usd"])} ({S["bucket_fine_share_pct"]}%)',
        "Trading-data fine share without the largest case": f'{S["bucket_fine_share_ex_largest_pct"]}%',
        "Trading-data cases (any label)": f'{S["bucket_cases_any_label"]} ({S["bucket_case_share_any_pct"]}%)',
        "Trading-data cases that also cite supervision or WSPs": f'{S["bucket_supervision_share_pct"]}%',
        "Largest single fine": usd(S["largest_case_fine_usd"]),
        "Tagger vs hand labels, tuning sample": f'{E["tuning_sample"]["primary_agree"]} of {E["tuning_sample"]["n"]}',
        "Tagger vs hand labels, holdout sample": f'{E["holdout_sample"]["primary_agree"]} of {E["holdout_sample"]["n"]}',
    }
    for label, want in expect.items():
        assert table_value(label) == want, label


def test_category_table():
    for c, row in CATS.items():
        m = re.search(r"^\| `" + c + r"` \| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", README, re.M)
        assert m, c
        assert m.group(1) == row["cases"]
        assert m.group(2).strip() == usd(row["fines_usd"])
        assert m.group(3).strip() == row["fine_share_pct"] + "%"
        assert m.group(4).strip() == usd(row["median_fine_usd"])
