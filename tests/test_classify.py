import json
import pathlib

from finmap.classify import labels, primary

RES = pathlib.Path(__file__).resolve().parent.parent / "results"


def test_trade_reporting():
    t = "the entry of findings that it failed to report trades to TRACE. The findings stated that x."
    assert primary(t) == "trade_reporting"


def test_vague_first_finding_uses_next_sentence():
    t = ("the entry of findings that it failed to supervise its securities transactions. "
         "The findings stated that daily trade surveillance reports were unreviewed. More.")
    assert primary(t) == "market_conduct"


def test_other_when_no_keywords():
    t = "the entry of findings that it failed to maintain net capital. The findings stated that it was short."
    assert primary(t) == "other"
    assert labels(t) == []


def test_multi_label():
    t = "the entry of findings that its AML program missed spoofing alerts and text messages."
    assert labels(t) == ["aml", "ecomms_records", "market_conduct"]


def test_hand_label_agreement_floor():
    ev = json.loads((RES / "eval.json").read_text())
    assert ev["holdout_sample"]["primary_agree"] / ev["holdout_sample"]["n"] >= 0.85
    assert ev["tuning_sample"]["primary_agree"] / ev["tuning_sample"]["n"] >= 0.9
