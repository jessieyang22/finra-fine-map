"""Download FINRA's monthly "Disciplinary and Other FINRA Actions" PDFs for 2026.

The PDFs stay in data/raw/ and are not committed (see .gitignore).
"""
import pathlib
import urllib.request

BASE = "https://www.finra.org/sites/default/files/"
# Paths exactly as linked from finra.org/rules-guidance/oversight-enforcement/disciplinary-actions
PATHS = {
    "2026-01": "2026-01/disciplinary-actions-january-2026.pdf",
    "2026-02": "2026-02/disciplinary-actions-february-2026.pdf",
    "2026-03": "2026-03/disciplinary-actions-March-2026.pdf",
    "2026-04": "2026-04/disciplinary-actions-April-2026.pdf",
    "2026-05": "2026-05/disciplinary-actions-May-2026.pdf",
    "2026-06": "2026-06/disciplinary-actions-june-2026.pdf",
    "2026-07": "2026-07/disciplinary-actions-july-2026.pdf",
    "2026-08": "2026-08/disciplinary-actions-august-2026.pdf",
    "2026-09": "2026-09/disciplinary-actions-september-2026.pdf",
    "2026-10": "2026-10/disciplinary-actions-october-2026.pdf",
    "2026-11": "2026-11/disciplinary-actions-november-2026.pdf",
    "2026-12": "2026-12/disciplinary-actions-december-2026.pdf",
}
RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for month, path in PATHS.items():
        out = RAW / f"{month}.pdf"
        if out.exists():
            continue
        req = urllib.request.Request(BASE + path, headers={"User-Agent": "finra-fine-map research script"})
        with urllib.request.urlopen(req, timeout=60) as r:
            out.write_bytes(r.read())
        print("saved", out.name)


if __name__ == "__main__":
    main()
