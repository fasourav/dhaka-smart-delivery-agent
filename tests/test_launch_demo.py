# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_launch_demo.py - Demo launcher test cases
# ------------------------------------------------------------

"""Unit tests for the Windows demo launcher helpers."""

from __future__ import annotations

import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from scripts import launch_demo

ROOT = Path(__file__).resolve().parents[1]


class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/_stcore/health":
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


class _AliveProcess:
    def __init__(self) -> None:
        self.returncode = None

    def poll(self) -> int | None:
        return self.returncode


class _DeadProcess:
    def __init__(self, code: int = 1) -> None:
        self.returncode = code

    def poll(self) -> int | None:
        return self.returncode


def _occupy_port(port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", port))
    sock.listen(1)
    return sock


def test_find_free_port_prefers_8501_when_available():
    port = launch_demo.find_free_port(preferred=8501)
    assert port == 8501 or port > 8501
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", port))


def test_find_free_port_skips_an_occupied_preferred_port():
    holder = None
    preferred = 8501
    try:
        holder = _occupy_port(preferred)
    except OSError:
        preferred = launch_demo.find_free_port(preferred=8501)
        holder = _occupy_port(preferred)
    try:
        chosen = launch_demo.find_free_port(preferred=preferred)
        assert chosen != preferred
        assert chosen > preferred
    finally:
        holder.close()


def test_wait_for_ready_succeeds_when_health_endpoint_responds():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        launch_demo.wait_for_ready(port, _AliveProcess(), timeout=5.0, interval=0.05)
    finally:
        server.shutdown()
        server.server_close()


def test_wait_for_ready_falls_back_to_tcp_when_health_path_is_missing():
    holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    holder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    holder.bind(("127.0.0.1", 0))
    holder.listen(1)
    port = holder.getsockname()[1]
    try:
        launch_demo.wait_for_ready(port, _AliveProcess(), timeout=3.0, interval=0.05)
    finally:
        holder.close()


def test_wait_for_ready_errors_if_streamlit_exits_early():
    with pytest.raises(RuntimeError, match="Streamlit"):
        launch_demo.wait_for_ready(59999, _DeadProcess(7), timeout=2.0, interval=0.05)


def test_streamlit_command_uses_module_and_headless_flags():
    command = launch_demo.streamlit_command(Path("app/Home.py"), 8501)
    assert command[:4] == [sys.executable, "-m", "streamlit", "run"]
    assert command[4] == "app/Home.py"
    assert command[command.index("--server.port") + 1] == "8501"
    assert command[command.index("--server.headless") + 1] == "true"
    assert command[command.index("--browser.gatherUsageStats") + 1] == "false"


def test_browser_command_opens_a_dedicated_app_window(tmp_path: Path):
    exe = tmp_path / "chrome.exe"
    profile = tmp_path / "profile"
    command = launch_demo.browser_command(exe, "http://127.0.0.1:8501", profile)
    assert command[0] == str(exe)
    assert "--app=http://127.0.0.1:8501" in command
    assert f"--user-data-dir={profile}" in command
    assert "--no-first-run" in command
    assert "--no-default-browser-check" in command


def test_windows_browser_paths_list_chrome_before_edge(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ProgramFiles", r"C:\Program Files")
    monkeypatch.setenv("ProgramFiles(x86)", r"C:\Program Files (x86)")
    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\demo\AppData\Local")

    paths = launch_demo._windows_browser_paths()
    chrome_indexes = [i for i, path in enumerate(paths) if path.name == "chrome.exe"]
    edge_indexes = [i for i, path in enumerate(paths) if path.name == "msedge.exe"]
    assert chrome_indexes
    assert edge_indexes
    assert max(chrome_indexes) < min(edge_indexes)


def test_find_browser_prefers_chrome_in_program_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    program_files = tmp_path / "Program Files"
    edge = program_files / "Microsoft" / "Edge" / "Application" / "msedge.exe"
    chrome = program_files / "Google" / "Chrome" / "Application" / "chrome.exe"
    edge.parent.mkdir(parents=True)
    chrome.parent.mkdir(parents=True)
    edge.write_text("", encoding="utf-8")
    chrome.write_text("", encoding="utf-8")

    monkeypatch.setenv("ProgramFiles", str(program_files))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "missing-x86"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "missing-local"))
    monkeypatch.setenv("PATH", "")

    found = launch_demo.find_browser()
    assert found == chrome


def test_find_browser_falls_back_to_edge_when_chrome_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    program_files = tmp_path / "Program Files"
    edge = program_files / "Microsoft" / "Edge" / "Application" / "msedge.exe"
    edge.parent.mkdir(parents=True)
    edge.write_text("", encoding="utf-8")

    monkeypatch.setenv("ProgramFiles", str(program_files))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "missing-x86"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "missing-local"))
    monkeypatch.setenv("PATH", "")

    found = launch_demo.find_browser()
    assert found == edge


def test_find_browser_prefers_chrome_on_path_over_edge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    chrome = tmp_path / "chrome.exe"
    edge = tmp_path / "msedge.exe"
    chrome.write_text("", encoding="utf-8")
    edge.write_text("", encoding="utf-8")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "no-pf"))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "no-x86"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "no-local"))
    monkeypatch.setenv("PATH", str(tmp_path))

    found = launch_demo.find_browser()
    assert found == chrome


def test_find_browser_falls_back_to_edge_on_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    edge = tmp_path / "msedge.exe"
    edge.write_text("", encoding="utf-8")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "no-pf"))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "no-x86"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "no-local"))
    monkeypatch.setenv("PATH", str(tmp_path))

    found = launch_demo.find_browser()
    assert found == edge


def test_find_browser_returns_none_when_neither_browser_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "no-pf"))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "no-x86"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "no-local"))
    monkeypatch.setenv("PATH", str(tmp_path / "empty-path"))
    assert launch_demo.find_browser() is None


def test_terminate_process_tree_stops_a_running_child():
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        launch_demo.terminate_process_tree(proc, timeout=2.0)
        assert proc.poll() is not None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def test_cleanup_temp_dir_removes_the_browser_profile(tmp_path: Path):
    profile = tmp_path / "browser-profile"
    nested = profile / "Default"
    nested.mkdir(parents=True)
    (nested / "Preferences").write_text("{}", encoding="utf-8")
    launch_demo.cleanup_temp_dir(profile)
    assert not profile.exists()


def test_shutdown_cleans_streamlit_browser_and_temp_dir(tmp_path: Path):
    streamlit_proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    browser_proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    profile = tmp_path / "session-profile"
    profile.mkdir()
    (profile / "lockfile").write_text("1", encoding="utf-8")
    try:
        launch_demo.shutdown(streamlit_proc, browser_proc, profile)
        assert streamlit_proc.poll() is not None
        assert browser_proc.poll() is not None
        assert not profile.exists()
    finally:
        for proc in (streamlit_proc, browser_proc):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_start_demo_bat_sets_repo_root_and_uses_venv_python():
    bat = (ROOT / "start_demo.bat").read_text(encoding="utf-8")
    assert 'cd /d "%~dp0"' in bat
    assert ".venv\\Scripts\\python.exe" in bat
    assert "scripts\\launch_demo.py" in bat
    assert "requirements.txt" in bat
    assert "pause" in bat.lower()
    assert "py -3" in bat
    assert "python3" in bat
