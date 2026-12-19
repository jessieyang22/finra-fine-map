"""Tag every 2026 FINRA firm fine and write aggregate results.

Writes results/summary.json, results/by_category.csv, results/by_month.csv,
results/eval.json (public), and data/cases.csv (per-case, local only).
"""
import csv
import hashlib
import json
import pathlib
import statistics

from finmap.classify import CATEGORIES, TOVEN_BUCKET, tag
from finmap.parse import parse_all

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
FIX = ROOT / "tests" / "fixtures"
ORDER = list(CATEGORIES) + ["other"]


def case_hash(case_no):
    return hashlib.sha256(case_no.encode()).hexdigest()[:12]


def evaluate(rows, fixture):
    gold = {r["case_hash"]: r["primary_label"] for r in csv.DictReader(open(fixture))}
    got = {case_hash(r["case_no"]): r for r in rows}
    n = len(gold)
    primary_ok = sum(got[h]["primary"] == g for h, g in gold.items())
    bucket_ok = sum(got[h]["toven_primary"] == (g in TOVEN_BUCKET) for h, g in gold.items())
    return {"n": n, "primary_agree": primary_ok, "bucket_agree": bucket_ok}


def pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


def run():
    rows = [tag(r) for r in parse_all()]
    RES.mkdir(exist_ok=True)
    total = sum(r["fine_usd"] for r in rows)
    n = len(rows)

    by_cat = []
    for c in ORDER:
        sub = [r for r in rows if r["primary"] == c]
        dollars = sum(r["fine_usd"] for r in sub)
        by_cat.append({
            "category": c, "cases": len(sub), "case_share_pct": pct(len(sub), n),
            "fines_usd": round(dollars), "fine_share_pct": pct(dollars, total),
            "median_fine_usd": round(statistics.median([r["fine_usd"] for r in sub])) if sub else 0,
            "cases_any_label": sum(1 for r in rows if c in r["labels"]) if c != "other" else len(sub),
        })
    with open(RES / "by_category.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(by_cat[0]))
        w.writeheader()
        w.writerows(by_cat)

    months = sorted({r["report_month"] for r in rows})
    by_month = []
    for m in months:
        sub = [r for r in rows if r["report_month"] == m]
        b = [r for r in sub if r["toven_primary"]]
        by_month.append({"report_month": m, "cases": len(sub), "fines_usd": round(sum(r["fine_usd"] for r in sub)),
                         "bucket_cases": len(b), "bucket_fines_usd": round(sum(r["fine_usd"] for r in b))})
    with open(RES / "by_month.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(by_month[0]))
        w.writeheader()
        w.writerows(by_month)

    bucket = [r for r in rows if r["toven_primary"]]
    bucket_any = [r for r in rows if r["toven_any"]]
    bucket_dollars = sum(r["fine_usd"] for r in bucket)
    top = max(rows, key=lambda r: r["fine_usd"])
    rest = [r for r in rows if r is not top]
    rest_total = sum(r["fine_usd"] for r in rest)
    summary = {
        "source": "FINRA monthly Disciplinary and Other FINRA Actions, Jan to Dec 2026 reports, Firms Fined sections",
        "firm_fine_cases": n,
        "total_fines_usd": round(total),
        "median_fine_usd": round(statistics.median(r["fine_usd"] for r in rows)),
        "bucket_categories": list(TOVEN_BUCKET),
        "bucket_cases_primary": len(bucket),
        "bucket_case_share_pct": pct(len(bucket), n),
        "bucket_fines_usd": round(bucket_dollars),
        "bucket_fine_share_pct": pct(bucket_dollars, total),
        "bucket_cases_any_label": len(bucket_any),
        "bucket_case_share_any_pct": pct(len(bucket_any), n),
        "largest_case_category": top["primary"],
        "largest_case_fine_usd": round(top["fine_usd"]),
        "bucket_fine_share_ex_largest_pct": pct(sum(r["fine_usd"] for r in bucket if r is not top), rest_total),
        "bucket_supervision_share_pct": pct(sum(r["supervision"] for r in bucket), len(bucket)),
        "all_supervision_share_pct": pct(sum(r["supervision"] for r in rows), n),
        "bucket_median_fine_usd": round(statistics.median(r["fine_usd"] for r in bucket)) if bucket else 0,
        "other_median_fine_usd": round(statistics.median(r["fine_usd"] for r in rows if not r["toven_primary"])),
        "cases_with_restitution": sum(1 for r in rows if r["restitution_usd"] > 0),
    }
    (RES / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    ev = {"tuning_sample": evaluate(rows, FIX / "hand_labels.csv"),
          "holdout_sample": evaluate(rows, FIX / "holdout_labels.csv")}
    (RES / "eval.json").write_text(json.dumps(ev, indent=2) + "\n")

    # Per-case file names firms, so it stays local (gitignored).
    (ROOT / "data").mkdir(exist_ok=True)
    with open(ROOT / "data" / "cases.csv", "w", newline="") as f:
        keys = ["report_month", "firm", "case_no", "action_date", "fine_usd", "restitution_usd", "primary", "labels", "supervision", "manual"]
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "labels": ";".join(r["labels"])})
    return summary, by_cat, ev


if __name__ == "__main__":
    s, c, e = run()
    print(json.dumps(s, indent=2))
    for row in c:
        print(row)
    print(json.dumps(e))
