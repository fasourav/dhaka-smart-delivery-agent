# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: scripts/launch_demo.py - Start Streamlit and the demo app window
# Starts Fardin's Streamlit app (app/Home.py)
# ------------------------------------------------------------

"""Start Streamlit, open a dedicated app window, and shut down when it closes.

Used by start_demo.bat on Windows. Safe to run directly:

    python scripts/launch_demo.py
"""

from __future__ import annotations

import atexit
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT = ROOT / "app" / "Home.py"
DEFAULT_PORT = 8501
HEALTH_PATH = "/_stcore/health"
HOST = "127.0.0.1"

_streamlit_proc: subprocess.Popen | None = None
_browser_proc: subprocess.Popen | None = None
_temp_dir: Path | None = None
_shutting_down = False


def find_free_port(preferred: int = DEFAULT_PORT, host: str = HOST) -> int:
    """Return preferred if it is free, otherwise the next free localhost port."""
    port = preferred
    while port <= 65535:
        if tcp_open(port, host=host, timeout=0.15):
            port += 1
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, port))
            except OSError:
                port += 1
                continue
        return port
    raise RuntimeError("No free localhost port was found.")


def streamlit_command(entrypoint: Path, port: int, python: str | None = None) -> list[str]:
    """Build the Streamlit launch command required by the Windows demo."""
    return [
        python or sys.executable,
        "-m",
        "streamlit",
        "run",
        str(entrypoint),
        "--server.port",
        str(port),
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
    ]


def health_url(port: int, host: str = HOST) -> str:
    return f"http://{host}:{port}{HEALTH_PATH}"


def http_health_ok(port: int, host: str = HOST, timeout: float = 0.6) -> bool:
    try:
        with urllib.request.urlopen(health_url(port, host), timeout=timeout) as response:
            status = getattr(response, "status", 200)
            return 200 <= int(status) < 300
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False


def tcp_open(port: int, host: str = HOST, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def is_ready(port: int) -> bool:
    """True when Streamlit answers /_stcore/health, or the port accepts TCP."""
    return http_health_ok(port) or tcp_open(port)


def wait_for_ready(
    port: int,
    process: subprocess.Popen | _Pollable,
    timeout: float = 60.0,
    interval: float = 0.2,
) -> None:
    """Poll until Streamlit is ready, or raise if it crashes or times out."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        code = process.poll()
        if code is not None:
            raise RuntimeError(
                f"Streamlit exited before it became ready (exit code {code}). "
                "Read the messages above for the error."
            )
        if is_ready(port):
            return
        time.sleep(interval)
    raise TimeoutError(
        f"Streamlit did not become ready on http://{HOST}:{port} within {timeout:.0f} seconds."
    )


def _windows_browser_paths() -> list[Path]:
    program_files = [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        os.environ.get("LOCALAPPDATA", ""),
    ]
    relatives = [
        Path("Google") / "Chrome" / "Application" / "chrome.exe",
        Path("Microsoft") / "Edge" / "Application" / "msedge.exe",
    ]
    paths: list[Path] = []
    for relative in relatives:
        for base in program_files:
            if not base:
                continue
            paths.append(Path(base) / relative)
    return paths


def _path_candidate(name: str) -> Path | None:
    which = shutil.which(name)
    if which:
        return Path(which)
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if not folder:
            continue
        candidate = Path(folder) / name
        if candidate.is_file():
            return candidate
    return None


def find_browser() -> Path | None:
    """Return Chrome if installed, otherwise Edge, otherwise None."""
    seen: set[Path] = set()
    for candidate in _windows_browser_paths():
        resolved = candidate
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.is_file():
            return resolved
    for name in ("chrome.exe", "chrome", "msedge.exe", "msedge"):
        found = _path_candidate(name)
        if found is not None and found.is_file():
            return found
    return None


def browser_command(executable: Path, url: str, user_data_dir: Path) -> list[str]:
    """Open the app in a standalone Chromium window with a private profile."""
    return [
        str(executable),
        f"--app={url}",
        f"--user-data-dir={user_data_dir}",
        "--no-first-run",
        "--no-default-browser-check",
    ]


def terminate_process_tree(proc: subprocess.Popen | None, timeout: float = 5.0) -> None:
    """Stop a process and its children. On Windows, fall back to taskkill /T /F."""
    if proc is None:
        return
    if proc.poll() is None:
        try:
            proc.terminate()
        except OSError:
            pass
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pass
    if sys.platform == "win32" and proc.pid:
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        try:
            proc.wait(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        return
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass


def cleanup_temp_dir(path: Path | None) -> None:
    if path is None:
        return
    shutil.rmtree(path, ignore_errors=True)


def shutdown(
    streamlit_proc: subprocess.Popen | None = None,
    browser_proc: subprocess.Popen | None = None,
    temp_dir: Path | None = None,
) -> None:
    """Stop Streamlit and the app window, then delete the temporary browser profile."""
    global _shutting_down
    streamlit_proc = streamlit_proc if streamlit_proc is not None else _streamlit_proc
    browser_proc = browser_proc if browser_proc is not None else _browser_proc
    temp_dir = temp_dir if temp_dir is not None else _temp_dir
    terminate_process_tree(browser_proc)
    terminate_process_tree(streamlit_proc)
    cleanup_temp_dir(temp_dir)
    _shutting_down = True


def _profile_in_use(user_data_dir: Path) -> bool:
    markers = ("lockfile", "SingletonLock", "SingletonCookie", "SingletonSocket")
    return any((user_data_dir / name).exists() for name in markers)


def _windows_profile_processes(user_data_dir: Path) -> bool:
    if sys.platform != "win32":
        return False
    needle = str(user_data_dir).replace("'", "''")
    command = (
        "Get-CimInstance Win32_Process | "
        f"Where-Object {{ $_.CommandLine -like '*{needle}*' }} | "
        "Select-Object -ExpandProperty ProcessId"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return bool(result.stdout.strip())


def browser_session_running(proc: subprocess.Popen | None, user_data_dir: Path) -> bool:
    if proc is not None and proc.poll() is None:
        return True
    if _profile_in_use(user_data_dir):
        return True
    return _windows_profile_processes(user_data_dir)


def wait_for_app_window(
    browser_proc: subprocess.Popen,
    streamlit_proc: subprocess.Popen,
    user_data_dir: Path,
    start_timeout: float = 20.0,
    interval: float = 0.3,
) -> None:
    """Return when the dedicated browser window has been opened and then closed."""
    started = False
    deadline = time.monotonic() + start_timeout
    while True:
        if streamlit_proc.poll() is not None:
            raise RuntimeError("Streamlit stopped while the app window was open.")
        running = browser_session_running(browser_proc, user_data_dir)
        if running:
            started = True
        elif started:
            return
        elif time.monotonic() > deadline:
            raise RuntimeError("The app window did not stay open.")
        time.sleep(interval)


def wait_for_manual_stop(streamlit_proc: subprocess.Popen) -> None:
    print()
    print("The app is running in your default browser.")
    print("Press Enter in this window to stop Streamlit, or close this window.")
    print()
    while streamlit_proc.poll() is None:
        try:
            import select

            if sys.platform == "win32":
                import msvcrt

                if msvcrt.kbhit():
                    msvcrt.getwch()
                    return
                time.sleep(0.2)
                continue
            ready, _, _ = select.select([sys.stdin], [], [], 0.2)
            if ready:
                sys.stdin.readline()
                return
        except (EOFError, OSError, ValueError):
            time.sleep(0.2)
    raise RuntimeError("Streamlit stopped unexpectedly.")


def _install_signal_handlers() -> None:
    def _handle(signum, frame) -> None:  # noqa: ARG001
        shutdown()
        raise SystemExit(0)

    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        sig = getattr(signal, name, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, _handle)
        except (ValueError, OSError):
            pass
    atexit.register(shutdown)


def _popen(command: list[str], **kwargs) -> subprocess.Popen:
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", subprocess.CREATE_NEW_PROCESS_GROUP)
    return subprocess.Popen(command, **kwargs)


def main() -> int:
    global _streamlit_proc, _browser_proc, _temp_dir

    os.chdir(ROOT)
    if not ENTRYPOINT.is_file():
        print(f"Could not find the Streamlit app at {ENTRYPOINT}.")
        return 1

    _install_signal_handlers()
    port = find_free_port()
    url = f"http://{HOST}:{port}"
    print(f"Starting the Dhaka Smart Delivery Agent on {url} ...")

    _streamlit_proc = _popen(
        streamlit_command(ENTRYPOINT, port),
        cwd=str(ROOT),
    )
    try:
        wait_for_ready(port, _streamlit_proc)
    except (RuntimeError, TimeoutError) as exc:
        print(str(exc))
        shutdown()
        return 1

    print("Streamlit is ready.")
    browser = find_browser()
    try:
        if browser is None:
            print("Google Chrome and Microsoft Edge were not found.")
            webbrowser.open(url)
            wait_for_manual_stop(_streamlit_proc)
            return 0

        _temp_dir = Path(tempfile.mkdtemp(prefix="dhaka-demo-browser-"))
        print(f"Opening the app in a dedicated window ({browser.name}).")
        print("Close that window to stop the demo.")
        _browser_proc = _popen(
            browser_command(browser, url, _temp_dir),
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_for_app_window(_browser_proc, _streamlit_proc, _temp_dir)
        print("App window closed. Stopping Streamlit.")
        return 0
    except KeyboardInterrupt:
        print("\nStopping the demo.")
        return 0
    except RuntimeError as exc:
        print(str(exc))
        return 1
    finally:
        shutdown()


# Structural stand-in so wait_for_ready can accept simple test doubles.
class _Pollable:
    def poll(self) -> int | None:  # pragma: no cover
        raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
