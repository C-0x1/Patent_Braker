"""Create the offline demo and export JSON plus Markdown."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from patent_braker_local_client import PatentBrakerLocalClient

if len(sys.argv) not in {2, 3}:
    raise SystemExit("Usage: export_project.py <launch-url> [output-directory]")
out = Path(sys.argv[2] if len(sys.argv) == 3 else ".").resolve()
out.mkdir(parents=True, exist_ok=True)
client = PatentBrakerLocalClient.from_launch_url(sys.argv[1])
case_id = client.create_demo()
(out / f"{case_id}.json").write_bytes(client.export_json(case_id))
(out / f"{case_id}.md").write_bytes(client.export_markdown(case_id))
print(out)
