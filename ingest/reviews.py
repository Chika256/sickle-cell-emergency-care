"""Check each pain relief figure against the hospital review it came from.

    python -m ingest.reviews

I read the reviews and typed the figures into data/published/pain_relief.csv by hand. This
downloads all 28 reviews and stops if a quoted phrase is not on the page recorded for it.
"""

import csv
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from pypdf import PdfReader

REVIEWS = Path("data/published/reviews.csv")
FIGURES = Path("data/published/pain_relief.csv")
RAW = Path("data/raw/reviews")


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def trust_of(name: str) -> str:
    """'Lewisham and Greenwich (Lewisham)' names one hospital in a trust."""
    return re.sub(r" \(.*\)$", "", name)


def squash(text: str) -> str:
    """PDF text breaks lines and words in odd places, so compare without any spaces."""
    return re.sub(r"\s+", "", text)


def download(url: str) -> Path:
    path = RAW / url.rsplit("/", 1)[1]
    if not path.exists():
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
        response.raise_for_status()
        path.write_bytes(response.content)
    return path


def missing(figures: list[dict[str, str]], files: dict[str, Path]) -> list[str]:
    readers = {}
    problems = []
    for row in figures:
        trust = trust_of(row["trust"])
        reader = readers.setdefault(trust, PdfReader(files[trust]))
        page = reader.pages[int(row["page"]) - 1].extract_text()
        if squash(row["phrase"]) not in squash(page):
            problems.append(f"{row['trust']}, page {row['page']}: {row['phrase']}")
    return problems


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    reviews = read(REVIEWS)
    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(download, [review["url"] for review in reviews]))
    files = {review["trust"]: path for review, path in zip(reviews, paths, strict=True)}
    figures = read(FIGURES)
    if problems := missing(figures, files):
        raise SystemExit("Not found in the reviews:\n" + "\n".join(problems))
    print(f"All {len(figures)} figures found in the reviews they came from")


if __name__ == "__main__":
    main()
