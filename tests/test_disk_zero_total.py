"""Regression tests for a filesystem that reports a zero or unusable total (issue #39)."""

import json

from sysguard.checks import evaluate_disk
from sysguard.cli import run
from sysguard.host import HostReader


def test_evaluate_disk_zero_total_is_unknown():
    finding = evaluate_disk(0.0, path="/", total_bytes=0, used_bytes=0, available_bytes=0)
    assert finding.check == "disk"
    assert finding.severity == "unknown"
    assert "unusable" in finding.message
    assert finding.detail == {
        "path": "/",
        "total_bytes": 0,
        "used_bytes": 0,
        "available_bytes": 0,
    }


def test_evaluate_disk_negative_total_is_unknown():
    finding = evaluate_disk(0.0, path="/data", total_bytes=-1, used_bytes=-1)
    assert finding.severity == "unknown"
    assert finding.detail == {"path": "/data", "total_bytes": -1, "used_bytes": -1}


def test_evaluate_disk_without_a_percentage_is_unknown():
    finding = evaluate_disk(None, path="/data")
    assert finding.severity == "unknown"
    assert "could not be computed" in finding.message
    assert finding.detail == {"path": "/data"}


def test_evaluate_disk_keeps_a_normal_total_ok():
    finding = evaluate_disk(50.0, path="/", total_bytes=1000, used_bytes=500, available_bytes=500)
    assert finding.severity == "ok"
    assert finding.detail["used_percent"] == 50.0
    assert finding.detail["total_bytes"] == 1000


class _ZeroTotalReader:
    def disk_usage_bytes(self, path):
        return 0, 0, 0


def test_cli_zero_total_is_unknown_not_ok(capsys):
    code = run(["--format", "json", "--only", "disk", "--fail-on", "warning"],
               reader=_ZeroTotalReader())
    data = json.loads(capsys.readouterr().out)
    disk = next(f for f in data["findings"] if f["check"] == "disk")
    assert disk["severity"] == "unknown"
    assert disk["message"] != "disk usage: 0.0%"
    assert data["summary"]["worst"] == "unknown"
    assert code == 0


class _Usage:
    total = 0
    used = 0
    free = 0


def test_host_reader_zero_total_is_unknown(monkeypatch):
    monkeypatch.setattr("sysguard.host.shutil.disk_usage", lambda path: _Usage())
    assert HostReader().disk_usage("/") is None


class _NoneDiskReader:
    def disk_usage(self, path):
        return None


def test_cli_reader_without_a_percentage_is_unknown(capsys):
    run(["--format", "json", "--only", "disk"], reader=_NoneDiskReader())
    data = json.loads(capsys.readouterr().out)
    disk = next(f for f in data["findings"] if f["check"] == "disk")
    assert disk["severity"] == "unknown"
