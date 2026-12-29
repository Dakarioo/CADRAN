"""Check references on the manufacturer's own product page, one by one.

Input: a CSV with the columns ``brand``, ``reference`` and ``url``. Output: one JSON line per reference
saying whether the page shows that reference, and under which name. Only the reference, the product name
and the technical values confirmed by the page are kept: no text, no picture, no price.

Each host is read slowly, its robots.txt is respected, and the script stops with a host at its first
refusal. A page that could not be read proves nothing: the reference then stays a candidate.

    uv run python scripts/verify_catalog.py references.csv evidence.jsonl [seconds between two pages]
"""

import csv
import html
import json
import re
import sys
import time
import urllib.robotparser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from cadran.config.settings import Settings
from cadran.normalization.reference import reference_key

DELAY_S = 3.0
"""Between two pages of one host, unless its robots.txt asks for more."""
REFUSALS = {401, 403, 429}
_JSON_LD = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.DOTALL)
_KEYWORDS = re.compile(r'<meta name="keywords" content="([^"]*)"')
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.DOTALL)


def read_host(host: str, rows: list[dict[str, str]], client: httpx.Client, pause: float) -> list[dict[str, Any]]:
    robots = urllib.robotparser.RobotFileParser()
    try:
        answer = client.get(f"https://{host}/robots.txt")
    except httpx.HTTPError as error:
        return [_result(row, f"unreachable: {type(error).__name__}") for row in rows]
    if answer.status_code in REFUSALS:
        return [_result(row, f"not requested: robots.txt answered {answer.status_code}") for row in rows]
    robots.parse(answer.text.splitlines() if answer.is_success else [])
    delay = max(DELAY_S, pause, float(robots.crawl_delay("*") or 0))
    results, refused = [], None
    for row in rows:
        if refused:
            results.append(_result(row, f"not requested: the site answered {refused} before"))
            continue
        if not robots.can_fetch("*", row["url"]):
            results.append(_result(row, "not requested: excluded by robots.txt"))
            continue
        time.sleep(delay)
        try:
            page = client.get(row["url"])
        except httpx.HTTPError as error:
            results.append(_result(row, f"unreachable: {type(error).__name__}"))
            continue
        if page.status_code in REFUSALS:
            refused = page.status_code
        if not page.is_success:
            results.append(_result(row, f"HTTP {page.status_code}"))
            continue
        results.append(_result(row, None, page.text))
    return results


def _result(row: dict[str, str], failure: str | None, text: str = "") -> dict[str, Any]:
    names, codes, description = ([], [], "") if failure else _identity(text)
    key = reference_key(row["brand"], row["reference"])
    shown = next((code for code in codes if reference_key(row["brand"], code) == key), None)
    if shown is None:
        written = re.search(rf"(?<![A-Z0-9])({_spelling(key)})(?![A-Z0-9])", " | ".join(names).upper())
        shown = written[1] if written else None
    return {
        "brand": row["brand"],
        "reference": row["reference"],
        "url": row["url"],
        "checked_at": datetime.now(UTC).date().isoformat(),
        "confirmed": shown is not None,
        "failure": failure or (None if shown else "the page does not show the reference"),
        "published_reference": shown,
        "published_name": names[0] if shown and names else None,
        "diameters_mm": sorted(
            {value.replace(",", ".") for value in re.findall(r"(\d{2}(?:[.,]\d{1,2})?) ?mm\b", description)}
        )
        if shown
        else [],
        "water_resistance_m": _water_resistance(description) if shown else [],
    }


def _spelling(key: str) -> str:
    """The same reference, with or without separators between its characters."""
    return r"[.\-/ ]?".join(map(re.escape, key))


def _identity(text: str) -> tuple[list[str], list[str], str]:
    """Names, codes and plain text of the product shown by the page."""
    names, codes = [], []
    for block in _JSON_LD.findall(text):
        try:
            content = json.loads(block, strict=False)
        except json.JSONDecodeError:
            continue
        for item in content if isinstance(content, list) else [content]:
            if isinstance(item, dict) and item.get("@type") == "Product":
                names.append(html.unescape(str(item.get("name") or "")))
                codes += [str(item[field]) for field in ("mpn", "sku") if item.get(field)]
    names += [_plain(found[1]) for pattern in (_TITLE, _KEYWORDS) if (found := pattern.search(text))]
    return [name for name in names if name], codes, _plain(text)


def _water_resistance(description: str) -> list[int]:
    metres = {int(value) for value in re.findall(r"\b(\d{2,3}) ?(?:m|mètres|metres|meters)\b", description)}
    metres |= {10 * int(value) for value in re.findall(r"\b(\d{1,2}) ?(?:bar|bars|atm|ATM)\b", description)}
    return sorted(metres)


def _plain(text: str) -> str:
    text = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", text, flags=re.DOTALL)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def main(source: Path, target: Path, pause: float = DELAY_S) -> None:
    by_host: dict[str, list[dict[str, str]]] = defaultdict(list)
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            by_host[httpx.URL(row["url"]).host].append(row)
    headers = {"User-Agent": Settings().user_agent}
    with (
        httpx.Client(headers=headers, timeout=20, follow_redirects=True) as client,
        ThreadPoolExecutor(max_workers=len(by_host) or 1) as pool,
    ):
        batches = pool.map(lambda item: read_host(item[0], item[1], client, pause), by_host.items())
        results = [result for batch in batches for result in batch]
    target.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in results), encoding="utf-8")
    print(f"{sum(item['confirmed'] for item in results)} références confirmées sur {len(results)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
