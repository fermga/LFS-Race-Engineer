"""Synthetic Quick Tunnel checks. Never run cloudflared or open a network connection."""

from __future__ import annotations

import io
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import Mock, call, patch

import pytest

from lfs_telemetry.app import observer_tunnel as tunnel

_URL = "https://four-local-example-words.trycloudflare.com"
_ORIGIN = "http://127.0.0.1:13241"
_ADDRESS = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", 443))]
_VERSION = b"cloudflared version 2026.9.2 (built 2026-09-22-0000 UTC)\r\n"
_WINDOWS = pytest.mark.skipif(sys.platform != "win32", reason="Windows desktop process isolation")


def _output() -> bytes:
    lines = [
        "Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):",
        _URL,
    ]
    table = "".join(f"2026-12-23T12:34:56Z INF |  {line:100}  |\r\n" for line in lines)
    return (table + "2026-12-23T12:34:58Z INF Registered tunnel connection connIndex=0\n").encode()


@pytest.mark.parametrize(
    ("version", "ok"),
    [
        (_VERSION, True),
        (b"cloudflared version 2026.12.2", True),
        (b"cloudflared version 2027.1.0", True),
        (b"cloudflared version 2026.9.1", True),
        (b"cloudflared version 2026.9.2-rc", False),
        (b"other tool 2027.1.0", False),
        (b"error: need cloudflared version 2026.9.2", False),
    ],
)
def test_connector_reports_a_stable_cloudflared_release(version, ok):
    assert tunnel._version_ok(version) is ok


@pytest.mark.parametrize(
    "link",
    [
        "http://x.trycloudflare.com",
        "https://trycloudflare.com",
        _URL + ".example.test",
        _URL + ":443",
        _URL + "/other",
        _URL + "?key=private",
        _URL + "@example.test",
        _URL + "#x",
        "https://a.b.trycloudflare.com",
        "https://-a.trycloudflare.com",
        "https://a-.trycloudflare.com",
        "https://" + "a" * 64 + ".trycloudflare.com",
    ],
)
def test_only_the_exact_https_hostname_is_accepted(link):
    output = _output().replace(_URL.encode(), link.encode())
    assert tunnel._invitation(io.BytesIO(output)) == "config"


def test_registration_is_required_and_unrelated_links_are_ignored():
    assert tunnel._invitation(io.BytesIO(_URL.encode())) == "start"
    assert tunnel._invitation(io.BytesIO(_output().split(b"Registered")[0])) == "start"
    unrelated = b"INF | https://unrelated.trycloudflare.com |\n"
    assert (
        tunnel._invitation(io.BytesIO(unrelated + b"INF Registered tunnel connection")) == "start"
    )
    data = unrelated + _output()
    assert tunnel._invitation(io.BytesIO(data)) == _URL


@pytest.fixture
def settings(tmp_path):
    exe = tmp_path / "cloudflared-windows-amd64.exe"
    exe.touch()
    work = tmp_path / "empty"
    work.mkdir()
    (work / "config.yml").write_bytes(b"{}\n")
    return exe, work


@pytest.fixture(autouse=True)
def resolver(monkeypatch):
    resolve = Mock(return_value=_ADDRESS)
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    return resolve


def test_only_the_loopback_pairing_port_reaches_the_connector(settings, monkeypatch, caplog):
    exe, work = settings
    for name in (
        "TUNNEL_CONFIG",
        "TUNNEL_URL",
        "TUNNEL_TOKEN",
        "TUNNEL_METRICS",
        "TUNNEL_LOGFILE",
        "HTTPS_PROXY",
    ):
        monkeypatch.setenv(name, "unrelated")
    monkeypatch.setenv("PATH", str(work.parent))
    notify = Mock()
    with patch.object(subprocess, "run") as version, patch.object(subprocess, "Popen") as start:
        version.return_value = subprocess.CompletedProcess([], 0, _VERSION)
        process = start.return_value.__enter__.return_value
        process.stdout = io.BytesIO(_output())
        process.poll.return_value = None
        assert tunnel._serve(exe, 13241, work, notify) == "closed"
        assert notify.call_args_list == [call("waiting_dns"), call(_URL)]
        assert version.call_args.args[0] == [str(exe), "--version"]
        assert start.call_args.args[0] == [
            str(exe),
            "tunnel",
            "--config",
            str(work / "config.yml"),
            "--no-autoupdate",
            "--metrics",
            "127.0.0.1:0",
            "--url",
            _ORIGIN,
        ]
        for options in (start.call_args.kwargs, version.call_args.kwargs):
            assert options["cwd"] == work
            assert options["stdin"] == subprocess.DEVNULL
            assert options["stdout"] == subprocess.PIPE
            assert options["stderr"] == subprocess.STDOUT
            assert not options.get("shell")
            assert "unrelated" not in options["env"].values()
            assert options["env"]["USERPROFILE"] == str(work)
            assert options["env"].get("PATH") != os.environ["PATH"]
    assert _URL not in caplog.text


def test_registration_waits_for_dns_before_sharing_the_url(settings, resolver):
    exe, work = settings
    notify = Mock()
    resolver.side_effect = [socket.gaierror(), socket.gaierror(), [], _ADDRESS]
    with patch.object(subprocess, "run") as version, patch.object(subprocess, "Popen") as start:
        version.return_value = subprocess.CompletedProcess([], 0, _VERSION)
        process = start.return_value.__enter__.return_value
        process.stdout = io.BytesIO(_output())
        process.poll.return_value = None

        def wait(timeout):
            notify.assert_called_once_with("waiting_dns")
            assert timeout == tunnel._DNS_RETRY
            raise subprocess.TimeoutExpired("synthetic", timeout)

        process.wait.side_effect = wait
        assert tunnel._serve(exe, 13241, work, notify) == "closed"
        assert process.wait.call_count == 3
        assert resolver.call_count == 4
        resolver.assert_called_with(_URL.removeprefix("https://"), 443, type=socket.SOCK_STREAM)
        assert notify.call_args_list == [call("waiting_dns"), call(_URL)]


@pytest.mark.parametrize("exit_during_resolution", [True, False])
def test_no_invitation_if_connector_exits_while_waiting_for_dns(
    settings, resolver, exit_during_resolution
):
    exe, work = settings
    notify = Mock()
    with patch.object(subprocess, "run") as version, patch.object(subprocess, "Popen") as start:
        version.return_value = subprocess.CompletedProcess([], 0, _VERSION)
        process = start.return_value.__enter__.return_value
        process.stdout = io.BytesIO(_output())
        if exit_during_resolution:
            process.poll.side_effect = [None, 1, 1]
        else:
            resolver.side_effect = socket.gaierror()
            process.poll.side_effect = [None, 1]
            process.wait.return_value = 1
        assert tunnel._serve(exe, 13241, work, notify) == "closed"
        assert resolver.call_count == 1
        notify.assert_called_once_with("waiting_dns")


def test_unsafe_inputs_or_unknown_executable_never_start_a_tunnel(settings):
    exe, work = settings
    notify = Mock()
    with patch.object(subprocess, "run") as version, patch.object(subprocess, "Popen") as start:
        for port in (0, -1, None, True, 65536, "80"):
            assert tunnel._serve(exe, port, work, notify) == "config"
        assert tunnel._serve(Path("cloudflared.exe"), 100, work, notify) == "missing"
        other = exe.with_name("another.exe")
        other.touch()
        assert tunnel._serve(other, 100, work, notify) == "missing"
        version.assert_not_called()
        version.return_value = subprocess.CompletedProcess([], 0, b"unknown version")
        assert tunnel._serve(exe, 100, work, notify) == "version"
        (work / "config.yml").write_bytes(b"ingress: []")
        assert tunnel._serve(exe, 100, work, notify) == "config"
        version.assert_called_once()
        start.assert_not_called()
        notify.assert_not_called()


def test_unexpected_destination_terminates_without_retry_or_raw_diagnostics(
    settings, caplog, resolver
):
    exe, work = settings
    notify = Mock()
    with patch.object(subprocess, "run") as version, patch.object(subprocess, "Popen") as start:
        version.return_value = subprocess.CompletedProcess([], 0, _VERSION)
        process = start.return_value.__enter__.return_value
        process.stdout = io.BytesIO(
            _output().replace(_URL.encode(), b"https://unrelated.example.test")
        )
        process.poll.return_value = None
        assert tunnel._serve(exe, 13241, work, notify) == "config"
        process.kill.assert_called_once()
        start.assert_called_once()
    notify.assert_not_called()
    resolver.assert_not_called()
    assert not caplog.text


def test_failed_tunnel_thread_start_can_be_closed_without_joining_an_unstarted_thread(settings):
    exe, _ = settings
    instance = tunnel.EngineerTunnel(exe, 13241)
    with (
        patch.object(tunnel.threading.Thread, "start", side_effect=RuntimeError("no threads")),
        pytest.raises(RuntimeError, match="no threads"),
    ):
        instance.start()
    instance.close()
    assert instance.status() == ("", "closed")


def test_failed_registration_timer_cannot_leave_the_invitation_waiting_forever(settings):
    exe, _ = settings
    instance = tunnel.EngineerTunnel(exe, 13241)
    with (
        patch.object(tunnel.threading.Timer, "start", side_effect=RuntimeError("no threads")),
        patch.object(subprocess, "Popen") as spawn,
    ):
        instance._run()
    spawn.assert_not_called()
    assert instance.status() == ("", "start")
    assert not instance.waiting_dns and instance._timer is None


def test_no_process_for_invalid_parameters_and_closing_before_start(settings):
    exe, _ = settings
    with patch.object(subprocess, "Popen") as spawn:
        invalid = tunnel.EngineerTunnel(exe, 0)
        invalid.start()
        invalid._thread.join(timeout=3)
        assert invalid.status() == ("", "config")
        cancelled = tunnel.EngineerTunnel(exe, 13241)
        cancelled.close()
        cancelled.start()
        assert cancelled.status() == ("", "closed")
        spawn.assert_not_called()


@_WINDOWS
def test_detection_uses_only_the_installer_directories(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path))
    (tmp_path / "cloudflared.exe").touch()
    roots = {0x26: tmp_path / "programs", 0x2A: tmp_path / "programs-x86"}

    def folder(_window, key, _token, _options, output):
        output.value = str(roots[key])
        return 0

    monkeypatch.setattr(tunnel.ctypes.windll.shell32, "SHGetFolderPathW", folder)
    assert tunnel.find_cloudflared() is None
    expected = roots[0x2A] / "cloudflared" / "cloudflared.exe"
    expected.parent.mkdir(parents=True)
    expected.touch()
    assert tunnel.find_cloudflared() == expected
    preferred = tmp_path / "cloudflared-windows-amd64.exe"
    preferred.touch()
    assert tunnel.find_cloudflared(str(preferred)) == preferred
    preferred.unlink()
    assert tunnel.find_cloudflared(str(preferred)) == expected
    assert tunnel.find_cloudflared("cloudflared.exe") == expected
    assert tunnel.find_cloudflared(r"\\server\share\cloudflared.exe") == expected
    expected.unlink()
    assert tunnel.find_cloudflared(str(preferred)) is None


@_WINDOWS
@pytest.mark.parametrize("windowed", [False, True])
def test_invalid_worker_input_round_trips_even_without_python_streams(tmp_path, windowed):
    exe = Path(sys.executable).with_name("pythonw.exe" if windowed else "python.exe")
    if not exe.is_file():
        pytest.skip("Interpreter is not installed")
    source = str(Path(tunnel.__file__).resolve().parents[2])
    script = (
        "import sys; sys.stdin=sys.stdout=sys.stderr=None; "
        "from lfs_telemetry.app.observer_tunnel import main; raise SystemExit(main([]))"
    )
    result = subprocess.run(
        [str(exe), "-c", script],
        creationflags=subprocess.CREATE_NO_WINDOW,
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": source},
        input=b"{}\n",
        capture_output=True,
        timeout=10,
        check=True,
    )
    assert result.stdout == b"config\n" and not result.stderr


@_WINDOWS
def test_failed_job_setup_aborts_before_sending_the_invitation(settings, monkeypatch):
    exe, _ = settings
    workers = []

    def fail(worker):
        workers.append(worker)
        raise OSError("Job creation denied")

    monkeypatch.setattr(tunnel, "_kill_on_close", fail)
    instance = tunnel.EngineerTunnel(exe, 13241)
    instance.start()
    instance._thread.join(timeout=5)
    try:
        assert instance.status() == ("", "start")
        assert len(workers) == 1 and workers[0].poll() is not None
    finally:
        instance.close()


@_WINDOWS
@pytest.mark.parametrize(
    "mode",
    ["ready", "timeout", "cancel", "dns_timeout", "dns_cancel", "closed", "bad", "premature"],
)
def test_worker_lifetime_is_bounded_and_no_secrets_in_arguments(settings, monkeypatch, mode):
    exe, _ = settings
    popen = subprocess.Popen
    workers = []
    messages = {
        "timeout": "",
        "cancel": "",
        "dns_timeout": "waiting_dns\n",
        "dns_cancel": "waiting_dns\n",
        "bad": "waiting_dns\nbad host\n",
        "premature": _URL + "\n",
    }
    payload = messages.get(mode, "waiting_dns\n" + _URL + "\n").encode()
    script = (
        "import os,time,json; params=json.loads(os.read(0,4096)); "
        "assert len(params)==2 and params[1]==13241; "
        + (f"os.write(1,{payload!r}); " if payload else "")
        + ("time.sleep(20)" if mode != "closed" else "")
    )

    def fake(args, **kwargs):
        assert args == [sys.executable, "-m", "lfs_telemetry.app.observer_tunnel"]
        assert not kwargs.get("shell") and kwargs["creationflags"] == subprocess.CREATE_NO_WINDOW
        proc = popen([sys.executable, "-c", script], **kwargs)
        workers.append(proc)
        return proc

    monkeypatch.setattr(subprocess, "Popen", fake)
    if mode == "timeout":
        monkeypatch.setattr(tunnel, "_START_TIMEOUT", 0.5)
    if mode == "dns_timeout":
        monkeypatch.setattr(tunnel, "_DNS_TIMEOUT", 0.2)
    instance = tunnel.EngineerTunnel(exe, 13241)
    try:
        assert not instance.waiting_dns
        instance.start()
        instance.start()
        deadline = time.monotonic() + 5
        while not instance.status()[1] and (mode != "ready" or not instance.status()[0]):
            assert time.monotonic() < deadline
            if (mode == "cancel" and workers and workers[0].stdin.closed) or (
                mode == "dns_cancel" and instance.waiting_dns
            ):
                if mode == "dns_cancel":
                    # A late callback from the previous deadline must be harmless.
                    instance._finish("timeout", "registering")
                    assert instance.waiting_dns
                    assert instance._timer.interval == 15 * 60
                else:
                    assert not instance.waiting_dns
                    assert instance._timer.interval == 120
                assert instance.status() == ("", "")
                instance.close()
                assert not instance._thread.is_alive()
                break
            time.sleep(0.01)
        assert not instance.waiting_dns
        assert instance._timer is None
        if mode == "ready":
            instance._finish("timeout", "waiting_dns")
        assert (
            instance.status()
            == {
                "ready": (_URL, ""),
                "timeout": ("", "timeout"),
                "cancel": ("", "closed"),
                "dns_cancel": ("", "closed"),
                "dns_timeout": ("", "timeout"),
                "closed": ("", "closed"),
                "bad": ("", "start"),
                "premature": ("", "start"),
            }[mode]
        )
    finally:
        instance.close()
        instance.close()
    assert len(workers) == 1 and workers[0].poll() is not None
    assert not instance._thread.is_alive()
    assert not instance.status()[0]
