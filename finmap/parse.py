"""Split each monthly PDF's "Firms Fined" section into one row per case."""
import pathlib
import re

import pymupdf

RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"

HEADER_NOISE = re.compile(r"\n\s*\nDisciplinary and Other FINRA Actions \| [A-Za-z]+ \d{4}\s*\n\s*\n\s*\n\d+\n")
DATE = re.compile(r"\) ([A-Z][a-z]+ \d{1,2}, \d{4}) [\u2013-]")
FINE = re.compile(r"\bfined (?:a total of |an aggregate of )?\$([\d,]+(?:\.\d+)?)(?: million)?")
RESTITUTION = re.compile(r"restitution[^$.]{0,80}?\$([\d,]+)")


def pdf_text(path):
    text = "".join(page.get_text() for page in pymupdf.open(path))
    return HEADER_NOISE.sub("\n", text)


def firms_fined_section(text):
    """Text between the 'Firms Fined' heading and the next section heading."""
    m = re.search(r"\nFirms Fined\s*\n", text)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"\n(Individuals? (Barred|Suspended)|Decisions? Issued|Complaints? Filed|Firms? Expelled|Firms? Suspended|Firms? Sanctioned|Firms? Cancelled)\b", rest)
    return rest[: end.start()] if end else rest


def money(s):
    return float(s.replace(",", ""))


def parse_fine(body):
    m = FINE.search(body)
    if not m:
        return 0.0
    val = money(m.group(1))
    if m.group(0).endswith("million"):
        val *= 1_000_000
    return val


def parse_month(path):
    """Every case in the section ends with "(FINRA Case #...)", so split on that."""
    month = pathlib.Path(path).stem
    section = " ".join(firms_fined_section(pdf_text(path)).split())
    rows = []
    for m in re.finditer(r"(.*?)\(FINRA Case #\s*([0-9A-Z]+)\)", section):
        body = m.group(1).strip()
        if "(CRD #" not in body:
            continue
        name = body.split("(CRD #")[0].strip()
        date = DATE.search(body)
        r = RESTITUTION.search(body)
        rows.append({
            "report_month": month,
            "firm": name,
            "case_no": m.group(2),
            "action_date": date.group(1) if date else "",
            "fine_usd": parse_fine(body),
            "restitution_usd": money(r.group(1)) if r else 0.0,
            "text": body + f" (FINRA Case #{m.group(2)})",
        })
    return rows


def parse_all(raw=RAW):
    rows, seen = [], set()
    for pdf in sorted(pathlib.Path(raw).glob("2026-*.pdf")):
        for row in parse_month(pdf):
            key = row["case_no"] or (row["report_month"], row["firm"])
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)
    return rows
