"""Create a manual claim case and request live mapping.

Usage:
  python manual_case.py 'http://127.0.0.1:PORT/?token=TOKEN'

A valid configured API key/model/account is required for analysis.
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
claim = "1. A sensing system comprising an emitter, a detector, and a processor configured to estimate distance from a returned signal."
client = PatentBrakerLocalClient.from_launch_url(bootstrap)
case_id = client.create_manual(claim)
print("created:", case_id)
job_id = client.analyze(case_id)
print("analysis job:", job_id)
print(client.wait_job(job_id, timeout=1200).payload)
analysis = client.case(case_id).get("analysis")
print(analysis)
