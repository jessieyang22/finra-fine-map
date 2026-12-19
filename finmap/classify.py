"""Keyword tagger for what each FINRA firm fine was about.

Each case gets a primary label (from the first finding FINRA lists) and a set of
all labels whose keywords show up anywhere in the findings.
"""
import re

CATEGORIES = {
    "trade_reporting": [
        r"\bTRACE\b", r"Trade Reporting", r"\bTRF\b", r"\bORF\b", r"\bFNTRF\b", r"\bRTRS\b",
        r"Consolidated Audit Trail", r"\bCAT\b", r"\bOATS\b", r"blue sheet", r"\bLOPR\b",
        r"Large Options Positions", r"Rule 60[56]\b", r"short interest", r"trade report",
        r"FINRA Rules? 6\d{3}", r"MSRB Rule G-14", r"order handling", r"handling of customers.? orders", r"execution time",
    ],
    "ecomms_records": [
        r"text messag", r"WhatsApp", r"off-channel", r"electronic communications",
        r"business-related (e-?mails|communications)", r"instant messag", r"messaging",
        r"Rule 17a-4", r"Rule 17a-3", r"books and records", r"FINRA Rule 4511",
        r"preserve\w*", r"lexicon",
    ],
    "market_conduct": [
        r"manipulat", r"spoof", r"layering", r"wash (trade|transaction)", r"prearranged",
        r"marking the close", r"ramping", r"front-?running", r"trading ahead",
        r"Regulation SHO", r"short sale", r"\blocate", r"Rule 20[034]\b", r"best execution",
        r"FINRA Rule 5310", r"execution quality", r"market access", r"15c3-5", r"Regulation NMS", r"Regulation National",
        r"intermarket sweep", r"\bISOs?\b", r"Rule 611", r"trade surveillance", r"surveillance reports",
        r"FINRA Rule 52[17]0", r"tender", r"Rule 14e-4", r"price and size controls", r"erroneous",
        r"mark-?ups?", r"mark-?downs?", r"order routing", r"limit orders",
    ],
    "aml": [
        r"\bAML\b", r"anti-money laundering", r"FINRA Rule 3310", r"suspicious activit",
        r"\bSARs?\b", r"Customer Identification", r"\bCIP\b", r"beneficial owner",
    ],
    "sales_practice": [
        r"Reg BI", r"Regulation Best Interest", r"Rule 15l-1", r"suitab", r"excessive trading",
        r"churn", r"discretion", r"annuit", r"mutual fund", r"alternative investment",
        r"Form CRS", r"recommend", r"options account", r"Unit Investment Trust", r"\bUITs?\b",
        r"breakpoint", r"concentration",
    ],
}
TOVEN_BUCKET = ("trade_reporting", "ecomms_records", "market_conduct")
SUPERVISION = re.compile(r"supervisory system|written supervisory procedures|\bWSPs?\b|FINRA Rule 3110|reasonably supervise", re.I)
MANUAL = re.compile(r"\bmanual(ly)?\b|by hand|spreadsheet", re.I)

_COMPILED = {k: [re.compile(p) for p in v] for k, v in CATEGORIES.items()}


def findings(text):
    """The findings part of the entry, with sanction boilerplate dropped."""
    k = text.find("findings that")
    return text[k + len("findings that"):] if k >= 0 else text


def first_finding(text):
    f = findings(text)
    end = f.find("The findings stated")
    return f[:end] if end > 0 else f[:600]


def second_sentence(text):
    """The first "The findings stated..." sentence, which spells out a vague first finding."""
    f = findings(text)
    start = f.find("The findings stated")
    if start < 0:
        return ""
    end = f.find(". ", start)
    return f[start:end if end > 0 else None]


def labels(text):
    f = findings(text)
    return sorted(k for k, pats in _COMPILED.items() if any(p.search(f) for p in pats))


def primary(text):
    """Category hit earliest in the first finding, else in the next sentence, else other."""
    for part in (first_finding(text), second_sentence(text)):
        best, pos = None, None
        for k, pats in _COMPILED.items():
            for p in pats:
                m = p.search(part)
                if m and (pos is None or m.start() < pos):
                    best, pos = k, m.start()
        if best:
            return best
    return "other"


def tag(row):
    t = row["text"]
    labs = labels(t)
    prim = primary(t)
    return {
        **row,
        "primary": prim,
        "labels": labs,
        "toven_primary": prim in TOVEN_BUCKET,
        "toven_any": any(l in TOVEN_BUCKET for l in labs),
        "supervision": bool(SUPERVISION.search(findings(t))),
        "manual": bool(MANUAL.search(findings(t))),
    }
