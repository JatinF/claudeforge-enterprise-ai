"""Write coding and DORA reports. Does not launch Claude Code."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from forge.coding import run_coding_bench
from forge.dora import dashboard


def main() -> None:
    coding = run_coding_bench()
    board = dashboard(coding)
    out = ROOT / "benchmarks" / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "coding_report.json").write_text(json.dumps(coding, indent=2) + "\n", encoding="utf-8")
    (out / "dora_space.json").write_text(json.dumps(board, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": coding["passed"], "n": coding["n"], "deploy_freq": board["dora"]["deployment_frequency"]}))


if __name__ == "__main__":
    main()
