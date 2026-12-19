# finra-fine-map

What did FINRA actually fine broker-dealers for in 2026, and how much of it was about trading data?

This repo reads all twelve of FINRA's 2026 monthly "Disciplinary and Other FINRA Actions" reports, pulls out every case in the "Firms Fined" sections, tags what each fine was about, and adds up the dollars. Every number below comes from code in this repo and is checked against the results files by a test.

## Why this exists

[TovenAI](https://www.ycombinator.com/companies/tovenai) (YC Summer 2026, New York) builds AI agents for compliance teams at institutional trading firms. Per its YC page and launch post, its agents do things like trade reconstruction (rebuilding a trade's full event sequence with evidence) and electronic communications surveillance, with connectors into systems like Bloomberg, CME, and NICE Actimize.

A natural question for anyone selling into that buyer is which compliance failures regulators actually price. FINRA publishes every firm fine with a plain-English summary of the findings, so that question can be answered from public data instead of guessed.

## Headline (2026 reports, firm fines only)

"Trading-data" here means a case whose main finding is about trade and order reporting, communications and books-and-records, or market conduct surveillance (manipulation, Reg SHO, best execution, Reg NMS, and similar). Those are the buckets that look like trade reconstruction and surveillance work.

| Metric | Value |
|---|---|
| Firm fine cases | 123 |
| Total fines | $58,535,000 |
| Median fine | $125,000 |
| Trading-data cases (primary) | 44 (35.8%) |
| Trading-data fines (primary) | $38,985,000 (66.6%) |
| Trading-data fine share without the largest case | 49.3% |
| Trading-data cases (any label) | 61 (49.6%) |
| Trading-data cases that also cite supervision or WSPs | 93.2% |
| Largest single fine | $20,000,000 |
| Tagger vs hand labels, tuning sample | 29 of 30 |
| Tagger vs hand labels, holdout sample | 18 of 20 |

What stands out

- About a third of firm fine cases were mainly about trading data, but they carried two thirds of the dollars. The single largest fine of the year ($20 million) was a market conduct case about trade surveillance reports that went unreviewed for long stretches. Even with that case removed, trading-data cases are about half of all fine dollars.
- Almost every trading-data case (93.2%) also says the firm's supervisory system or written supervisory procedures were not reasonably designed. In other words, FINRA usually isn't only fining the bad report or the missed pattern, it is fining the review process that should have caught it.
- Market conduct cases had the highest median fine of any bucket ($225,000 vs $125,000 overall).

## By primary category

| Category | Cases | Fines | Share of fines | Median fine |
|---|---|---|---|---|
| `trade_reporting` | 19 | $3,445,000 | 5.9% | $125,000 |
| `ecomms_records` | 7 | $2,150,000 | 3.7% | $125,000 |
| `market_conduct` | 18 | $33,390,000 | 57.0% | $225,000 |
| `aml` | 12 | $2,605,000 | 4.5% | $137,500 |
| `sales_practice` | 21 | $5,145,000 | 8.8% | $70,000 |
| `other` | 46 | $11,800,000 | 20.2% | $142,500 |

`other` is mostly net capital and customer reserve, offering filings, account statements, complaint reporting, registration, and research disclosures. Month-by-month totals are in `results/by_month.csv`.

## How it works

1. `finmap/fetch.py` downloads the twelve 2026 monthly PDFs from finra.org into `data/raw/`.
2. `finmap/parse.py` cuts out the "Firms Fined" section of each report and splits it into cases. Every case in that section ends with "(FINRA Case #...)", so that is the split point. It pulls the case number, the action date, and the fine. For "fined a total of $X, of which $Y is payable to FINRA" it keeps the total $X. Restitution is kept separate and not counted as a fine.
3. `finmap/classify.py` tags each case with keyword rules. The primary label comes from the first finding FINRA lists (the "findings that it failed to..." sentence). If that sentence is too vague to tag, it looks at the next sentence. "Any label" counts a case if a bucket's keywords show up anywhere in the findings.
4. `finmap/analyze.py` writes the aggregates to `results/` and a per-case file to `data/cases.csv`.

## Checking the tagger

Before writing any tagging rules I hand-labeled a random sample of 30 cases with one primary label each (`tests/fixtures/hand_labels.csv`). I tuned the rules on that sample, then labeled a fresh random holdout of 20 other cases (`tests/fixtures/holdout_labels.csv`). The first version of the tagger got 17 of 20 holdout cases right. After one change (falling back to the second sentence when the first finding is vague, plus adding "execution quality" to market conduct) it gets 18 of 20, and 20 of 20 on the trading-data yes or no question. That change was prompted by misses in the tuning sample and by reading the largest case, but the holdout was looked at before it, so treat the holdout number as slightly optimistic. Fixtures store a short hash of each case number, not firm names.

## Run it

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m finmap.fetch
.venv/bin/python -m finmap.analyze
.venv/bin/python -m pytest -q
```

`tests/test_readme_numbers.py` fails if any number in the two tables above differs from `results/`.

## Limits

- One year, one regulator. SEC, CFTC, and exchange actions (including the big off-channel communications sweeps) aren't here, so communications cases are likely undercounted relative to the whole market.
- Only the "Firms Fined" sections. Combined firm-and-individual cases, expulsions, and individual bars are left out, so this is a floor on what firms paid.
- Cases are grouped by the month FINRA reported them, not the month of the underlying conduct, which is often years earlier.
- Fines are as stated in the AWC. Some totals include amounts paid to other exchanges in the same settlement.
- Keyword tagging is blunt. One holdout miss was an AML case worded as "suspicious transactions," and another was a Reg NMS limit order display case.
- One $20 million case drives a lot of the dollar share, which is why the table also shows the number without it.

## Data and privacy

The FINRA PDFs and the per-case CSV name firms, so neither is committed (see `.gitignore`). Rerun `finmap.fetch` to rebuild them from finra.org. Only aggregates are published here.
