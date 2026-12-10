"""--fail-on unknown must fail CI on a finding that could not be audited (#40)."""

from sysguard.cli import build_parser, run


class _OkReader:
    def meminfo(self):
        return "MemTotal: 1000 kB\nMemAvailable: 500 kB\n"

    def loadavg(self):
        return "0.10 0.10 0.10 1/100 1\n"

    def ssh_config_read(self):
        return "PermitRootLogin no\n", True

    def cpu_count(self):
        return 4

    def disk_usage(self, path):
        return 50.0


class UnknownReader(_OkReader):
    """A failed sshd_config read produces an unknown finding."""

    def ssh_config_read(self):
        return "", False


class WarningReader(_OkReader):
    def ssh_config_read(self):
        return "PermitRootLogin yes\n", True


def _run(reader, *args) -> int:
    return run(["--format", "json", "--only", "ssh", *args], reader=reader)


def test_fail_on_unknown_exits_1_for_unknown(capsys):
    assert _run(UnknownReader(), "--fail-on", "unknown") == 1


def test_fail_on_unknown_exits_0_for_ok(capsys):
    assert _run(_OkReader(), "--fail-on", "unknown") == 0


def test_fail_on_unknown_exits_1_for_warning(capsys):
    assert _run(WarningReader(), "--fail-on", "unknown") == 1


def test_fail_on_warning_keeps_unknown_at_0(capsys):
    assert _run(UnknownReader(), "--fail-on", "warning") == 0


def test_fail_on_none_keeps_unknown_at_0(capsys):
    assert _run(UnknownReader(), "--fail-on", "none") == 0


def test_help_lists_unknown():
    assert "unknown" in build_parser().format_help()
