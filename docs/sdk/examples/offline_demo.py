"""Open a running Patent Braker instance's offline demo through the local SDK.

Usage:
  python offline_demo.py 'http://127.0.0.1:PORT/?token=TOKEN'

Alternatively set PATENT_BRAKER_URL.
"""
from __future__ import annotations
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from patent_braker_local_client import PatentBrakerLocalClient

bootstrap = sys.argv[1] if len(sys.argv) == 2 else os.environ.get("PATENT_BRAKER_URL", "")
if not bootstrap:
    raise SystemExit("Pass the complete one-time launch URL or set PATENT_BRAKER_URL.")
client = PatentBrakerLocalClient.from_launch_url(bootstrap)
print(client.status())
case_id = client.create_demo()
case = client.case(case_id)
print("case_id:", case_id)
print("title:", (case.get("patent") or {}).get("title", "Offline demo"))
print("atomic:", len((case.get("analysis") or {}).get("components", [])))
print("broad:", len((case.get("analysis") or {}).get("broad_components", [])))
print("workstreams:", case.get("counts", {}).get("workstreams", 0))
