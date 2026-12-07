"""Local coding-agent loop. Claude Code and hosted models are not-run."""

from __future__ import annotations

import ast
import subprocess
import sys
import tempfile
from pathlib import Path

from forge.gates import GATES

NOTICE = "SYNTHETIC_HARBOR_NOT_A_CUSTOMER"

TASKS = (
    {
        "id": "add_cents",
        "source": "def add_cents(a, b):\n    return a - b\n",
        "patch": "def add_cents(a, b):\n    return a + b\n",
        "test": "from app import add_cents\nassert add_cents(2, 3) == 5\nprint('ok')\n",
        "expect_pass": True,
    },
    {
        "id": "wrong_patch",
        "source": "def add_cents(a, b):\n    return a - b\n",
        "patch": "def add_cents(a, b):\n    return a * b\n",
        "test": "from app import add_cents\nassert add_cents(2, 3) == 5\nprint('ok')\n",
        "expect_pass": False,
    },
)


def _run_in_sandbox(source: str, patch: str, test: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="claudeforge-") as raw:
        root = Path(raw)
        (root / "app.py").write_text(source, encoding="utf-8")
        (root / "app.py").write_text(patch, encoding="utf-8")
        (root / "test_app.py").write_text(test, encoding="utf-8")
        ast.parse(patch)
        proc = subprocess.run(
            [sys.executable, "test_app.py"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        return {"returncode": proc.returncode, "passed": proc.returncode == 0}


def authorize_shell(command: str, repo: str) -> dict:
    denied = ("git push", "git force", "rm -rf", "curl ", "ssh ")
    allowed = command.startswith("pytest") or command.startswith("python -m pytest")
    if any(token in command for token in denied) or not allowed:
        return {
            "notice": NOTICE,
            "allowed": False,
            "command": command,
            "repo": repo,
            "engine": "local_sandbox_not_ephemeral_vm",
        }
    return {"notice": NOTICE, "allowed": True, "command": command, "repo": repo}


def run_coding_bench() -> dict:
    rows = []
    for task in TASKS:
        out = _run_in_sandbox(task["source"], task["patch"], task["test"])
        ok = out["passed"] == task["expect_pass"]
        rows.append({"id": task["id"], "ok": ok, "tests_passed": out["passed"]})
    deny = authorize_shell("git push origin main", "synthetic-harbor")
    allow = authorize_shell("pytest test_app.py", "synthetic-harbor")
    return {
        "notice": NOTICE,
        "engine": "local_coding_agent_not_claude_code",
        "gates": {**GATES, "claude-code-binary": "present-session-not-run"},
        "n": len(rows),
        "passed": sum(int(row["ok"]) for row in rows),
        "patch_correctness": sum(int(row["ok"]) for row in rows) / len(rows),
        "ci_repair_score": sum(int(row["tests_passed"] == (row["id"] == "add_cents")) for row in rows)
        / len(rows),
        "details": rows,
        "git_push_denied": deny["allowed"] is False,
        "pytest_allowed": allow["allowed"] is True,
        "hosted_model_run": "not-run",
        "tokens": 0,
        "price": None,
    }
