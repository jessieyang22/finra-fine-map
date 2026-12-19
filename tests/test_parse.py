import pathlib

import pytest

from finmap.parse import RAW, firms_fined_section, parse_all, parse_fine, pdf_text

HAVE_PDFS = len(list(RAW.glob("2026-*.pdf"))) == 12
needs_pdfs = pytest.mark.skipif(not HAVE_PDFS, reason="run python -m finmap.fetch first")


def test_parse_fine_plain():
    assert parse_fine("the firm was censured and fined $175,000, and required") == 175000


def test_parse_fine_total_and_million():
    assert parse_fine("censured, fined a total of $1.2 million, of which $178,027 is apportioned") == 1_200_000
    assert parse_fine("censured, fined $20 million, and required") == 20_000_000


def test_parse_fine_none():
    assert parse_fine("ordered to pay $145,072.62 in restitution") == 0.0


@needs_pdfs
def test_every_case_number_in_section_becomes_one_row():
    rows = parse_all()
    for pdf in sorted(RAW.glob("2026-*.pdf")):
        section = " ".join(firms_fined_section(pdf_text(pdf)).split())
        n_rows = sum(1 for r in rows if r["report_month"] == pdf.stem)
        assert section.count("FINRA Case #") == n_rows, pdf.stem


@needs_pdfs
def test_rows_are_clean():
    rows = parse_all()
    assert len({r["case_no"] for r in rows}) == len(rows)
    assert all(r["fine_usd"] > 0 for r in rows)
    assert all(r["action_date"] for r in rows)
    assert all("(CRD #" not in r["firm"] for r in rows)
