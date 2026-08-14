"""Patent Braker bootstrap: private localhost server plus the user's normal browser."""

from __future__ import annotations

import argparse
import fcntl
import json
import logging
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from .config import data_directory
from .constants import APP_NAME, APP_VERSION
from .logging_setup import configure_logging
from .secure_io import atomic_write_text
from .web_server import create_server

LOGGER = logging.getLogger(__name__)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the private Patent Braker localhost application.")
    parser.add_argument("--no-open", action="store_true", help="Start the local service without opening a browser.")
    parser.add_argument("--port", type=int, default=0, help="Bind a specific localhost port (default: choose an available port).")
    parser.add_argument("--print-url", action="store_true", help="Print the authenticated local URL in a machine-readable form.")
    return parser


def _open_browser(url: str) -> bool:
    """Open the authenticated local URL without invoking a shell."""

    candidates = []
    if os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"):
        if shutil_which("xdg-open"):
            candidates.append(["xdg-open", url])
        if shutil_which("gio"):
            candidates.append(["gio", "open", url])
    for command in candidates:
        try:
            subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return True
        except OSError:
            continue
    try:
        return bool(webbrowser.open_new_tab(url))
    except Exception:
        return False


def shutil_which(command: str) -> str | None:
    from shutil import which

    return which(command)


def _health_ready(port: int, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=0.75) as response:
                if response.status == 200:
                    return True
        except Exception:
            time.sleep(0.08)
    return False


def _open_existing(runtime_path: Path) -> bool:
    """Open a verified running instance; reject and remove stale runtime metadata."""

    try:
        if runtime_path.stat().st_size > 16_384:
            raise ValueError("runtime metadata is oversized")
        payload = json.loads(runtime_path.read_text(encoding="utf-8"))
        url = str(payload.get("url", ""))
        parsed = urllib.parse.urlsplit(url)
        port = int(parsed.port or 0)
        if (
            parsed.scheme != "http"
            or parsed.hostname != "127.0.0.1"
            or not 1 <= port <= 65535
            or parsed.path != "/"
            or not parsed.query.startswith("token=")
        ):
            raise ValueError("runtime URL is invalid")
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        try:
            runtime_path.unlink(missing_ok=True)
        except OSError:
            pass
        return False

    if not _health_ready(port, timeout=2.0):
        try:
            runtime_path.unlink(missing_ok=True)
        except OSError:
            pass
        return False

    print(f"[{APP_NAME}] Another verified instance is already running. Opening its private local page.", flush=True)
    if not _open_browser(url):
        print(f"[{APP_NAME}] Open this local URL in your browser:\n{url}", flush=True)
    return True


def run(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(sys.argv[1:] if argv is None else argv)
    if not 0 <= args.port <= 65535:
        print("--port must be between 0 and 65535.", file=sys.stderr)
        return 2

    configure_logging()
    private = data_directory()
    lock_path = private / "patent_braker.instance.lock"
    runtime_path = private / "runtime.json"
    lock_handle = lock_path.open("a+", encoding="utf-8")
    try:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0 if _open_existing(runtime_path) else 1

    server = None
    try:
        server, bootstrap_url = create_server(port=args.port)
        port = int(server.server_address[1])
        runtime = {
            "version": APP_VERSION,
            "pid": os.getpid(),
            "port": port,
            "url": bootstrap_url,
            "started_at": time.time(),
        }
        atomic_write_text(runtime_path, json.dumps(runtime, indent=2) + "\n", mode=0o600)

        print(f"[{APP_NAME}] Local service ready on 127.0.0.1:{port}.", flush=True)
        print(f"[{APP_NAME}] No embedded browser, Qt WebEngine, GPU, EGL, Vulkan, or graphics probe is used.", flush=True)
        print(f"[{APP_NAME}] Typical page opening time: 1–5 seconds. Keep this terminal open while using the application.", flush=True)
        if args.print_url:
            print(f"PATENT_BRAKER_URL={bootstrap_url}", flush=True)

        stop_once = threading.Event()

        def request_stop(_signum=None, _frame=None) -> None:
            if stop_once.is_set():
                return
            stop_once.set()
            print(f"\n[{APP_NAME}] Stopping local service…", flush=True)
            threading.Thread(target=server.shutdown, daemon=True).start()

        signal.signal(signal.SIGINT, request_stop)
        signal.signal(signal.SIGTERM, request_stop)

        if not args.no_open:
            def delayed_open() -> None:
                if _health_ready(port):
                    if not _open_browser(bootstrap_url):
                        print(f"[{APP_NAME}] Your desktop did not open a browser automatically. Open this local URL:\n{bootstrap_url}", flush=True)
                else:
                    print(f"[{APP_NAME}] The local health check did not answer within 5 seconds. Open this URL after checking the terminal:\n{bootstrap_url}", flush=True)

            threading.Thread(
                target=delayed_open,
                name="patent-braker-browser-opener",
                daemon=True,
            ).start()
        else:
            print(f"[{APP_NAME}] Browser auto-open disabled. Open this local URL:\n{bootstrap_url}", flush=True)

        LOGGER.info("Starting %s %s on private localhost port %s", APP_NAME, APP_VERSION, port)
        server.serve_forever(poll_interval=0.25)
        return 0
    except OSError as exc:
        print(f"[{APP_NAME}] ERROR: The private localhost service could not start: {exc}", file=sys.stderr, flush=True)
        return 1
    finally:
        if server is not None:
            server.server_close()
            server.context.jobs.shutdown()
        try:
            runtime_path.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        lock_handle.close()
        print(f"[{APP_NAME}] Stopped. It is safe to close the browser tab.", flush=True)
