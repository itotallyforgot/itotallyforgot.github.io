#!/usr/bin/env python3
"""Check that a built site is navigable.

Fails (exit 1) when:
- an essay page is not linked from /essays/ or from the home page,
- any internal href or src points at a file the build did not produce,
- an essay in a series does not link every other part of that series,
- a series is not numbered 1..n with no gaps or repeats,
- a page shows essay or front-page images (comics, charts) without loading
  /assets/js/zoom.js, which makes every one of them click-to-enlarge.

Usage: python3 scripts/check_site.py [--source DIR] SITE_DIR
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlparse

LINK = re.compile(r'(?:href|src)="([^"]+)"')
CONTENT_IMG = re.compile(r'<article\b.*?<img\b|class="[^"]*home-comic[^"]*".*?<img\b', re.S)
ZOOM = "/assets/js/zoom.js"
FIELD = re.compile(r'^(\w+):\s*"?(.*?)"?\s*$')


def front_matter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    block = text.split("---", 2)[1]
    return {m.group(1): m.group(2) for line in block.splitlines() if (m := FIELD.match(line))}


def links(html: Path) -> set:
    return set(LINK.findall(html.read_text(encoding="utf-8", errors="replace")))


def resolves(site: Path, url: str) -> bool:
    path = unquote(urlparse(url).path)
    target = site / path.lstrip("/")
    if path.endswith("/"):
        return (target / "index.html").is_file()
    return target.is_file() or (target / "index.html").is_file() or target.with_suffix(".html").is_file()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("--source", default=".")
    args = ap.parse_args()
    site, source = Path(args.site), Path(args.source)
    problems = []

    essays = sorted(p.parent.name for p in (site / "essays").glob("*/index.html"))
    if not essays:
        problems.append("no essay pages found under essays/*/index.html")
    for page in ("essays/index.html", "index.html"):
        listed = links(site / page)
        for slug in essays:
            if f"/essays/{slug}/" not in listed:
                problems.append(f"{page} does not link /essays/{slug}/")

    for html in site.rglob("*.html"):
        text = html.read_text(encoding="utf-8", errors="replace")
        if CONTENT_IMG.search(text) and ZOOM not in text:
            problems.append(f"{html.relative_to(site).as_posix()}: has comic or chart images but no {ZOOM} (click to zoom)")
        for url in links(html):
            if url.startswith("/") and not url.startswith("//") and not resolves(site, url):
                problems.append(f"{html.relative_to(site).as_posix()}: broken internal link {url}")

    series = defaultdict(list)
    for md in (source / "essays").glob("*/index.md"):
        fm = front_matter(md)
        if fm.get("series"):
            series[fm["series"]].append((fm.get("series_part", ""), md.parent.name))
    for name, parts in series.items():
        numbers = sorted(int(n) if n.isdigit() else -1 for n, _ in parts)
        if numbers != list(range(1, len(parts) + 1)):
            problems.append(f"series '{name}': part numbers {numbers} are not 1..{len(parts)}")
        for _, slug in parts:
            page = site / "essays" / slug / "index.html"
            if not page.is_file():
                continue
            found = links(page)
            for _, other in parts:
                if other != slug and f"/essays/{other}/" not in found:
                    problems.append(f"series '{name}': /essays/{slug}/ does not link part /essays/{other}/")

    for p in problems:
        print(f"FAIL {p}")
    print(f"{len(essays)} essays checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
