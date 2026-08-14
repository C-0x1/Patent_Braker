"""Create a mixed granular/broad workstream and wait for one candidate.

Usage:
  python workstream_candidate.py 'http://127.0.0.1:PORT/?token=TOKEN'

The offline demo supplies the mapped claim. Candidate generation itself requires
an active configured OpenAI key/model/account.
"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from patent_braker_local_client import PatentBrakerLocalClient

if len(sys.argv) != 2:
    raise SystemExit("Pass the complete one-time Patent Braker launch URL.")
client = PatentBrakerLocalClient.from_launch_url(sys.argv[1])
case_id = client.create_demo()
case = client.case(case_id)
analysis = case["analysis"]
granular = analysis["components"]
broad = analysis.get("broad_components", [])
if not granular or not broad:
    raise RuntimeError("The offline demo did not contain both granular and broad components.")
workstream = client.create_workstream(
    case_id,
    name="SDK mixed-lever example",
    component_ids=[granular[0]["id"], broad[0]["id"]],
    objective="Preserve the useful result through a materially different mechanism.",
    constraints="Treat every generated technical statement as a hypothesis requiring review.",
)
submission = client.generate_candidate(case_id, workstream["id"])
client.wait_job(str(submission["job_id"]), timeout=1800)
updated = client.case(case_id)
matching = [c for c in updated["candidates"].values() if c["workstream_id"] == workstream["id"]]
print(f"Case: {case_id}")
print(f"Workstream: {workstream['id']}")
print(f"Candidates: {len(matching)}")
