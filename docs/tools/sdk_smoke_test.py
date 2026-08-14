#!/usr/bin/env python3
"""Offline local-SDK smoke test for Patent Braker 5.2.0."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

DOC_ROOT = Path(__file__).resolve().parents[1]
SDK_ROOT = DOC_ROOT / "sdk" / "python"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True, help="Extracted Patent_Braker 5.2.0 source folder")
    args = parser.parse_args()
    source = args.source.expanduser().resolve()
    if not (source / "patent_braker" / "application.py").is_file():
        parser.error("--source must identify the extracted Patent_Braker source folder")

    with tempfile.TemporaryDirectory(prefix="patent_braker_sdk_smoke_") as temp:
        private = Path(temp)
        env = os.environ.copy()
        env.update({
            "PYTHONPATH": str(source),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PATENT_BRAKER_ROOT": str(source),
            "XDG_CONFIG_HOME": str(private / "config"),
            "XDG_DATA_HOME": str(private / "data"),
            "HOME": str(private / "home"),
        })
        for name in ("config", "data", "home"):
            (private / name).mkdir(parents=True, exist_ok=True)
        process = subprocess.Popen(
            [sys.executable, "-m", "patent_braker", "--no-open", "--print-url", "--port", "0"],
            cwd=source,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        launch_lines: list[str] = []
        launch_url = ""
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                line = process.stdout.readline() if process.stdout else ""
                if line:
                    launch_lines.append(line.rstrip())
                    if line.startswith("PATENT_BRAKER_URL="):
                        launch_url = line.strip().split("=", 1)[1]
                        break
                elif process.poll() is not None:
                    break
                else:
                    time.sleep(0.05)
            if not launch_url:
                raise RuntimeError(f"Local service did not print a launch URL. Output: {launch_lines}")

            sys.path.insert(0, str(SDK_ROOT))
            from patent_braker_local_client import PatentBrakerLocalClient  # type: ignore

            client = PatentBrakerLocalClient.from_launch_url(launch_url, request_timeout=10)
            status = client.status()
            if status.get("version") != "5.2.0":
                raise RuntimeError(f"Unexpected version: {status}")
            case_id = client.create_demo()
            case = client.case(case_id)
            if case.get("id") != case_id:
                raise RuntimeError("The local API did not return the requested case")
            analysis = case.get("analysis") or {}
            atomic = analysis.get("components") or []
            broad = analysis.get("broad_components") or []
            if not atomic or not broad:
                raise RuntimeError("Offline demo did not contain both atomic and broad design levers")
            exported = json.loads(client.export_json(case_id).decode("utf-8"))
            if (exported.get("exported_case") or {}).get("id") != case_id:
                raise RuntimeError("JSON export did not wrap the expected exported_case")
            markdown = client.export_markdown(case_id)
            if b"Original claim" not in markdown:
                raise RuntimeError("Markdown export did not contain the claim section")
            client.clear_recent_sessions()
            client.shutdown()
            print(json.dumps({
                "result": "PASS",
                "version": status.get("version"),
                "atomic_components": len(atomic),
                "broad_components": len(broad),
                "json_export_bytes": len(json.dumps(exported)),
                "markdown_export_bytes": len(markdown),
            }, indent=2))
            return 0
        finally:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
