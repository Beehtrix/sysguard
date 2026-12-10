"""Regression tests for non-finite disk percentages (issue #38)."""

import json

import pytest

from sysguard.checks import evaluate_disk
from sysguard.cli import run


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_evaluate_disk_rejects_non_finite_percentages(value):
    finding = evaluate_disk(value, path="/")
    assert finding.check == "disk"
    assert finding.severity == "unknown"
    assert str(value) in finding.message.lower()
    assert finding.detail == {}


def test_evaluate_disk_rejects_negative_percentage():
    finding = evaluate_disk(-1.0, path="/")
    assert finding.severity == "unknown"
    assert "-1.0" in finding.message
    assert finding.detail == {}


def test_evaluate_disk_keeps_normal_percentages():
    assert evaluate_disk(0.0).severity == "ok"
    assert evaluate_disk(90.0).severity == "warning"
    assert evaluate_disk(99.0).severity == "critical"


class _NanDiskReader:
    def disk_usage(self, path):
        return float("nan")


def test_cli_json_round_trip_with_bad_disk_reader_is_strict_json(capsys):
    code = run(["--format", "json", "--only", "disk"], reader=_NanDiskReader())
    output = capsys.readouterr().out

    def reject_constant(token):
        raise AssertionError(f"invalid JSON constant: {token}")

    report = json.loads(output, parse_constant=reject_constant)
    assert report["summary"]["worst"] == "unknown"
    assert report["findings"][0]["severity"] == "unknown"
    assert code == 0
