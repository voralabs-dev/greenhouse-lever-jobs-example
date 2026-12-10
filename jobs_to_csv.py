#!/usr/bin/env python3
"""Run the Vora Labs "ATS Career Site Jobs" Actor and save the rows to a CSV file.

Actor: https://apify.com/voralabs/ats-career-site-jobs  (Greenhouse and Lever public job boards)

    export APIFY_TOKEN=...           # your Apify API token
    python jobs_to_csv.py --companies companies.example.txt --out jobs.csv

For a schedule that returns only what changed since the last run:

    python jobs_to_csv.py --companies companies.example.txt --change-mode only \
        --first-run baseline --state-key my-watchlist --out changes.csv

The first "only" run with "--first-run baseline" saves a snapshot and writes no rows.
Later runs write rows whose changeStatus is new, updated or closed.

Running the Actor is billed by Apify pay-per-event pricing (one event per job row plus a
small start event). A new Apify account has free monthly credit. --max-charge caps the spend
for one run; the default is $0.50.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

ACTOR_ID = "voralabs/ats-career-site-jobs"

# Column order for the CSV. Names are the Actor's output field names.
CSV_COLUMNS = [
    "changeStatus",
    "status",
    "company",
    "ats",
    "jobTitle",
    "location",
    "department",
    "team",
    "employmentType",
    "remote",
    "postingUrl",
    "publishedAt",
    "updatedAt",
    "salarySummary",
    "dedupeKey",
    "scrapedAt",
]


def read_companies(path: Path) -> list[str]:
    """One board per line: a career page URL or a token like greenhouse:discord. # starts a comment."""
    companies: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            companies.append(line)
    return companies


def build_input(
    companies: list[str],
    *,
    keyword: str = "",
    location: str = "",
    change_mode: str = "off",
    first_run: str = "mark-new",
    state_key: str = "default",
) -> dict[str, Any]:
    """Build the Actor input. Field names match the Actor's input schema."""
    if not companies:
        raise ValueError("No companies given. Add at least one board URL or token.")
    if change_mode not in {"off", "annotate", "only"}:
        raise ValueError("change_mode must be off, annotate or only")
    if first_run not in {"mark-new", "baseline"}:
        raise ValueError("first_run must be mark-new or baseline")
    run_input: dict[str, Any] = {
        "companies": companies,
        "changeMode": change_mode,
        "firstRunBehavior": first_run,
        "stateKey": state_key,
        "includeDescription": False,
    }
    if keyword:
        run_input["keyword"] = keyword
    if location:
        run_input["location"] = location
    return run_input


def flatten(item: dict[str, Any]) -> dict[str, str]:
    """Turn one dataset item into CSV-ready strings (None becomes empty, lists are joined)."""
    row: dict[str, str] = {}
    for column in CSV_COLUMNS:
        value = item.get(column)
        if value is None:
            row[column] = ""
        elif isinstance(value, list):
            row[column] = " | ".join(str(v) for v in value)
        elif isinstance(value, bool):
            row[column] = "true" if value else "false"
        else:
            row[column] = str(value)
    return row


def write_csv(items: Iterable[dict[str, Any]], path: Path) -> int:
    count = 0
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for item in items:
            writer.writerow(flatten(item))
            count += 1
    return count


def summarize(items: Iterable[dict[str, Any]]) -> Counter:
    """Count rows by changeStatus (or 'open' when change tracking is off)."""
    return Counter((item.get("changeStatus") or "open") for item in items)


def fetch_items(client: Any, run_input: dict[str, Any], max_charge: Decimal) -> list[dict[str, Any]]:
    """Run the Actor, wait for it to finish, and return the default dataset items."""
    run = client.actor(ACTOR_ID).call(run_input=run_input, max_total_charge_usd=max_charge)
    if run is None:
        raise RuntimeError("The Actor run did not return a run object.")
    # apify-client 3.x returns a model object; older versions return a dict.
    dataset_id = getattr(run, "default_dataset_id", None) or run["defaultDatasetId"]
    return list(client.dataset(dataset_id).iterate_items())


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--companies", type=Path, required=True, help="Text file, one board URL or token per line")
    parser.add_argument("--out", type=Path, default=Path("jobs.csv"), help="CSV file to write (default jobs.csv)")
    parser.add_argument("--keyword", default="", help="Keep jobs whose text contains this (case-insensitive)")
    parser.add_argument("--location", default="", help="Keep jobs whose location contains this")
    parser.add_argument("--change-mode", choices=["off", "annotate", "only"], default="off")
    parser.add_argument("--first-run", choices=["mark-new", "baseline"], default="mark-new")
    parser.add_argument("--state-key", default="default", help="Separate watchlists use separate keys")
    parser.add_argument("--max-charge", default="0.50", help="Spend cap in USD for this run (default 0.50)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        print("Set APIFY_TOKEN to your Apify API token.", file=sys.stderr)
        return 2

    from apify_client import ApifyClient  # imported late so the helpers above work without it

    run_input = build_input(
        read_companies(args.companies),
        keyword=args.keyword,
        location=args.location,
        change_mode=args.change_mode,
        first_run=args.first_run,
        state_key=args.state_key,
    )
    items = fetch_items(ApifyClient(token), run_input, Decimal(args.max_charge))
    written = write_csv(items, args.out)
    counts = ", ".join(f"{k}: {v}" for k, v in sorted(summarize(items).items())) or "no rows"
    print(f"Wrote {written} rows to {args.out} ({counts})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
