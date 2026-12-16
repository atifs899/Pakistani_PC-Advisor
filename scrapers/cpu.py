"""Run with python -m scrapers.cpu --help."""

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests

from scrapers.stores.cpu import CATALOGS, parse_page

AGENT = "PCSearchAdviser/0.1"


def fetch(session, url):
    response = session.get(url, timeout=(8, 25), allow_redirects=False)
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code} at {url}")
    return response.content.decode("utf-8")


def crawl(store, limit, session):
    base = CATALOGS[store].url
    rules = RobotFileParser()
    robots = fetch(session, urljoin(base, "/robots.txt"))
    if "<html" in robots.lower() or "user-agent:" not in robots.lower():
        raise ValueError("unrecognized robots.txt")
    rules.parse(robots.splitlines())
    delay = max(2, rules.crawl_delay(AGENT) or 0)
    url = base
    rows, warnings = {}, []
    for number in range(1, limit + 1):
        if not rules.can_fetch(AGENT, url):
            raise ValueError(f"robots.txt excludes {url}")
        time.sleep(delay)
        html = fetch(session, url)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        items, href, issues = parse_page(store, html)
        warnings.extend(f"page {number}: {issue}" for issue in issues)
        for item in items:
            rows.setdefault(item["product_url"], dict(store=store, **item, source_page=url, observed_utc=stamp))
        if not href:
            break
        if number == limit:
            warnings.append("page limit reached, more listings available")
            break
        url = urljoin(url, href)
        if url not in {f"{base}?page={number+1}", f"{base}page/{number+1}/"}:
            raise ValueError(f"unexpected next page: {url}")
    return list(rows.values()), warnings


def main():
    parser = argparse.ArgumentParser(description="Collect CPU listing snapshots in data/raw")
    parser.add_argument("stores", nargs="+", choices=[*CATALOGS, "all"])
    parser.add_argument("--pages", type=int, default=1, help="maximum pages per store (default 1)")
    args = parser.parse_args()
    if args.pages < 1:
        parser.error("--pages must be positive")
    stores = CATALOGS if "all" in args.stores else dict.fromkeys(args.stores)
    output = Path(__file__).resolve().parents[1] / "data" / "raw"
    output.mkdir(parents=True, exist_ok=True)
    failed = False
    for store in stores:
        try:
            with requests.Session() as session:
                session.headers["User-Agent"] = AGENT
                rows, warnings = crawl(store, args.pages, session)
            for message in warnings:
                print(f"{store}: {message}")
            if not rows:
                raise ValueError("no valid prices")
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            directory = output / "build_only" if CATALOGS[store].build_only else output
            directory.mkdir(exist_ok=True)
            path = directory / f"{store}_cpu_{stamp}.csv"
            with path.open("x", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            print(f"{store}: {len(rows)} listings -> {path.name}", flush=True)
        except (requests.RequestException, ValueError) as exc:
            failed = True
            print(f"{store}: failed: {exc}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
