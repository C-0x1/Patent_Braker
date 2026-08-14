"""Reference orchestration outline for one manual claim.

This example intentionally stops before arbitrary candidate acceptance or filing
package generation. Professional review must decide which candidates/evidence to
accept and which assembly to use.
"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from patent_braker_local_client import PatentBrakerLocalClient

if len(sys.argv) != 3:
    raise SystemExit("Usage: full_workflow.py <launch-url> <claim-text-file>")
claim = Path(sys.argv[2]).read_text(encoding="utf-8")
client = PatentBrakerLocalClient.from_launch_url(sys.argv[1])
case_id = client.create_manual(claim)
case = client.case(case_id)
if not case.get("analysis"):
    job_id = client.analyze(case_id)
    client.wait_job(job_id, timeout=2400)
    case = client.case(case_id)
analysis = case["analysis"]
components = analysis["components"] + analysis.get("broad_components", [])
selected = [item["id"] for item in components[:3]]
workstream = client.create_workstream(
    case_id,
    name="API-assisted design review",
    component_ids=selected,
    objective="Preserve the intended engineering result through a distinguishable implementation.",
    constraints="Do not represent hypotheses as measured or legally conclusive.",
)
submission = client.generate_candidate(case_id, workstream["id"])
client.wait_job(str(submission["job_id"]), timeout=2400)
Path(f"{case_id}.json").write_bytes(client.export_json(case_id))
Path(f"{case_id}.md").write_bytes(client.export_markdown(case_id))
print(f"Created case {case_id}; review the candidate in Patent Braker before acceptance or assembly.")
