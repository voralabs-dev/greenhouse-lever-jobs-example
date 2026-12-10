"""Offline tests. No network, no Apify account, no spend."""

import csv
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jobs_to_csv as j  # noqa: E402


def test_read_companies_skips_comments_and_blanks(tmp_path):
    f = tmp_path / "c.txt"
    f.write_text("# header\nhttps://jobs.lever.co/spotify  # inline\n\nlever:wealthfront\n", encoding="utf-8")
    assert j.read_companies(f) == ["https://jobs.lever.co/spotify", "lever:wealthfront"]


def test_build_input_matches_actor_schema_field_names():
    run_input = j.build_input(["greenhouse:discord"], keyword="engineer", change_mode="only", first_run="baseline", state_key="w")
    assert run_input == {
        "companies": ["greenhouse:discord"],
        "changeMode": "only",
        "firstRunBehavior": "baseline",
        "stateKey": "w",
        "includeDescription": False,
        "keyword": "engineer",
    }


def test_build_input_rejects_bad_values():
    with pytest.raises(ValueError):
        j.build_input([])
    with pytest.raises(ValueError):
        j.build_input(["lever:x"], change_mode="sometimes")


def test_flatten_handles_none_lists_and_booleans():
    row = j.flatten({"company": "A", "remote": False, "department": None, "team": ["x", "y"], "jobTitle": "T"})
    assert row["remote"] == "false"
    assert row["department"] == ""
    assert row["team"] == "x | y"
    assert set(row) == set(j.CSV_COLUMNS)


def test_summarize_counts_change_status():
    items = [{"changeStatus": "new"}, {"changeStatus": "new"}, {"changeStatus": "closed"}, {"changeStatus": None}]
    assert dict(j.summarize(items)) == {"new": 2, "closed": 1, "open": 1}


class _Run:
    default_dataset_id = "DS1"


class _FakeActor:
    def __init__(self, calls):
        self.calls = calls

    def call(self, **kwargs):
        self.calls.append(kwargs)
        return _Run()


class _FakeDataset:
    def iterate_items(self):
        yield {"company": "Discord", "jobTitle": "Engineer", "changeStatus": "new"}


class _FakeClient:
    def __init__(self):
        self.calls = []
        self.actor_id = None

    def actor(self, actor_id):
        self.actor_id = actor_id
        return _FakeActor(self.calls)

    def dataset(self, dataset_id):
        assert dataset_id == "DS1"
        return _FakeDataset()


def test_fetch_items_passes_spend_cap_and_reads_dataset():
    client = _FakeClient()
    items = j.fetch_items(client, {"companies": ["lever:spotify"]}, Decimal("0.25"))
    assert client.actor_id == "voralabs/ats-career-site-jobs"
    assert client.calls[0]["max_total_charge_usd"] == Decimal("0.25")
    assert client.calls[0]["run_input"] == {"companies": ["lever:spotify"]}
    assert items[0]["company"] == "Discord"


def test_write_csv_roundtrip(tmp_path):
    out = tmp_path / "o.csv"
    n = j.write_csv([{"company": "Discord", "jobTitle": "A, B", "remote": None}], out)
    assert n == 1
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["jobTitle"] == "A, B"


def test_sample_csv_has_expected_header():
    sample = Path(__file__).resolve().parents[1] / "sample_output.csv"
    header = next(csv.reader(sample.open(encoding="utf-8")))
    assert header == j.CSV_COLUMNS
