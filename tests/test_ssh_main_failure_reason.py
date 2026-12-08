"""The main-config unknown finding must say why the file could not be audited (#33)."""

import json

from sysguard.cli import run
from sysguard.host import MAX_FILE_BYTES, HostReader


def _ssh_findings(capsys, reader):
    run(["--format", "json", "--fail-on", "none", "--only", "ssh"], reader=reader)
    return json.loads(capsys.readouterr().out)["findings"]


def test_symlinked_parent_directory_is_reported_with_reason(tmp_path, capsys):
    real = tmp_path / "real"
    real.mkdir()
    (real / "sshd_config").write_text("PermitRootLogin yes\n")
    linked = tmp_path / "etc_ssh"
    linked.symlink_to(real, target_is_directory=True)

    findings = _ssh_findings(capsys, HostReader(ssh_path=linked / "sshd_config"))

    assert [(f["check"], f["severity"]) for f in findings] == [("ssh", "unknown")]
    assert findings[0]["detail"]["reason"] == "symlink"


def test_missing_main_config_reports_missing(tmp_path, capsys):
    findings = _ssh_findings(capsys, HostReader(ssh_path=tmp_path / "absent"))

    assert findings[0]["detail"] == {
        "path": str(tmp_path / "absent"), "reason": "missing"
    }


def test_directory_as_main_config_reports_directory(tmp_path, capsys):
    config = tmp_path / "sshd_config"
    config.mkdir()

    findings = _ssh_findings(capsys, HostReader(ssh_path=config))

    assert findings[0]["detail"]["reason"] == "directory"


def test_oversized_main_config_reports_oversized(tmp_path, capsys):
    config = tmp_path / "sshd_config"
    config.write_bytes(b"#" + b"x" * MAX_FILE_BYTES)

    findings = _ssh_findings(capsys, HostReader(ssh_path=config))

    assert findings[0]["detail"]["reason"] == "oversized"


def test_symlinked_final_config_reports_symlink(tmp_path, capsys):
    target = tmp_path / "elsewhere.conf"
    target.write_text("PermitRootLogin yes\n")
    config = tmp_path / "sshd_config"
    config.symlink_to(target)

    findings = _ssh_findings(capsys, HostReader(ssh_path=config))

    assert findings[0]["detail"]["reason"] == "symlink"


def test_readable_main_config_has_no_unknown(tmp_path, capsys):
    config = tmp_path / "sshd_config"
    config.write_text("PermitRootLogin yes\n")

    findings = _ssh_findings(capsys, HostReader(ssh_path=config))

    assert [(f["check"], f["severity"]) for f in findings] == [
        ("ssh.root_login", "warning")
    ]
