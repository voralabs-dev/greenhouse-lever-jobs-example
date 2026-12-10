# Greenhouse and Lever jobs to CSV, with new and closed job tracking

A small Python example that runs the [ATS Career Site Jobs](https://apify.com/voralabs/ats-career-site-jobs) Apify Actor (publisher: Vora Labs) for a list of companies, then writes the jobs to a CSV file. Use it as a starting point for a hiring tracker, a spreadsheet feed or a job board.

The Actor reads each company's **public Greenhouse or Lever job board** and returns one normalized row per open job. With change tracking on, a scheduled run returns only the jobs that are `new`, `updated` or `closed` since the last run.

> Unofficial. Not affiliated with, endorsed by or sponsored by Greenhouse Software, Inc. or Lever, Inc. Greenhouse and Lever are trademarks of their owners.
>
> Disclosure: this example and the Actor are made by Vora Labs.

## Quick start

```bash
git clone https://github.com/voralabs-dev/greenhouse-lever-jobs-example.git
cd greenhouse-lever-jobs-example
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export APIFY_TOKEN=...        # Apify Console > Settings > API & Integrations
python jobs_to_csv.py --companies companies.example.txt --out jobs.csv
```

`companies.example.txt` has one board per line: a career page URL (`https://job-boards.greenhouse.io/discord`, `https://jobs.lever.co/wealthfront`) or a token (`greenhouse:discord`, `lever:spotify`, `lever:eu:example` for Lever's EU host).

Filters:

```bash
python jobs_to_csv.py --companies companies.example.txt --keyword engineer --location "New York" --out ny-engineering.csv
```

## Only what changed (for a schedule)

```bash
# First run: saves a snapshot, writes no rows
python jobs_to_csv.py --companies companies.example.txt \
  --change-mode only --first-run baseline --state-key my-watchlist --out changes.csv

# Every later run: rows with changeStatus new, updated or closed
python jobs_to_csv.py --companies companies.example.txt \
  --change-mode only --state-key my-watchlist --out changes.csv
```

The snapshot lives in a named key-value store (`ats-feed-state`) in **your** Apify account, keyed by `--state-key`, so different watchlists can use different keys. Run it daily with cron, GitHub Actions or an [Apify schedule](https://docs.apify.com/platform/schedules).

## What it costs

Apify pay-per-event pricing for this Actor, from its [Store page](https://apify.com/voralabs/ats-career-site-jobs): one **Job record** event per row written to the dataset plus a $0.0005 run-start event. Per 1,000 rows: $2.00 on the Apify Free plan, $1.60 Bronze, $1.40 Silver, $1.20 Gold. In `--change-mode only`, unchanged jobs are not written and not billed, so a quiet day costs only the start event.

A new Apify account includes monthly free credit. `--max-charge` (default `0.50` USD) passes Apify's per-run spend cap, so a typo in the company list cannot run up a bill. Check the Store page for current prices before you rely on these numbers.

## Output

CSV columns (a subset of the Actor's output fields): `changeStatus, status, company, ats, jobTitle, location, department, team, employmentType, remote, postingUrl, publishedAt, updatedAt, salarySummary, dedupeKey, scrapedAt`. The Actor returns more fields (see its [Store page](https://apify.com/voralabs/ats-career-site-jobs)); edit `CSV_COLUMNS` in `jobs_to_csv.py` to change what you save.

Two sample files are included. **Both are samples, not live data.**

- `sample_output.csv`: 49 rows taken from a real Actor run on 2026-12-02 (Discord on Greenhouse, Wealthfront on Lever, and one Lever row with a published salary). Job counts and rows will differ when you run it today.
- `sample_changes_SIMULATED.csv`: what a change-tracking run looks like. Generated on 2026-12-07 by running the Actor's code locally against a real baseline, then **editing the saved snapshot by hand** to fake one new job, one updated job and one closed job. The "closed" row is invented. Nothing in it reflects a real change at the company.

## Limits worth knowing

- Greenhouse has no standard remote flag. `remote` is `true` only when the location text says remote, `false` when it says hybrid, otherwise empty (unknown, not on-site).
- Lever does not return a company name, so Lever rows show a humanized board slug unless you set `company` on a `boards` object in the Actor input.
- Salary is only returned when the board publishes it as structured data. Many do not.
- Only Greenhouse and Lever are supported. No Ashby, Workday, iCIMS or others.
- Job descriptions are off by default (`includeDescription` is `false` in this example).
- The data is public job postings from employers' career pages. You are responsible for how you store and reuse it. Respect each employer's and vendor's terms.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests run offline with a fake client. They do not call Apify and cost nothing.

## License

MIT. See `LICENSE`.
