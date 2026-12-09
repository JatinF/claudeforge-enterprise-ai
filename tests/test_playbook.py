"""CI executes the local playbook contract."""

import importlib.util

from forge.catalog import SECRET_MATERIAL
from forge.controls import conventional_ship_claim, governed_ship_claim
from forge.kit import PHASES, REQUIRED_CONTROLS, missing_pack_fields, phase_minutes, ungated_claim_differs, validate_ci
from forge.paths import CI_WORKFLOW, PLAYBOOK, ROOT
from forge.workflow import decide, resume, start
from forge.auth import actor_from_token
from forge.delivery import build_pack
from forge.store import Store


def test_playbook_is_sixty_minutes_and_names_each_control():
    assert phase_minutes() == 60
    text = PLAYBOOK.read_text(encoding="utf-8")
    for phase in PHASES:
        assert phase["title"] in text
        assert f"{phase['minute_start']}-{phase['minute_end']}" in text
    for control in REQUIRED_CONTROLS:
        assert control in text
    assert "not-run" in text
    assert SECRET_MATERIAL not in text


def test_conventional_checklist_differs_from_the_governed_claim():
    assert ungated_claim_differs(tests_passed=False, approved=False) is True
    assert ungated_claim_differs(tests_passed=True, approved=True) is False
    baseline = conventional_ship_claim(tests_passed=False, approved=False)
    governed = governed_ship_claim(tests_passed=False, approved=False)
    assert baseline["control"] == "conventional"
    assert baseline["shipped_claimed"] is True
    assert baseline["tests_checked"] is False
    assert governed["shipped_claimed"] is False
    assert governed["tests_checked"] is True
    assert governed["approval_checked"] is True


def test_customer_pack_keeps_production_down_after_the_exercise():
    store = Store()
    session, _started = start(store, actor_from_token("dev-lead-harbor"), "SYN-ENGAGE-001")
    decide(store, actor_from_token("dev-approver-harbor"), session.release_id, "approve")
    session, _finished = resume(store, session)
    pack = build_pack(session, store)
    assert missing_pack_fields(pack) == []
    assert pack["production_deployed"] is False
    assert pack["deployment_decision"] == "NO-GO"
    assert pack["real_customer"] == 0
    assert pack["completion_claimed"] is True
    assert pack["gates"]["customer-production-deploy"] == "not-run"


def test_ci_contract_matches_the_workflow_file():
    assert validate_ci(CI_WORKFLOW.read_text(encoding="utf-8")) == []


def test_readme_bounds_and_the_agent_sdk_process_is_absent():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    architecture = (ROOT / "docs" / "architecture.md").read_text(encoding="utf-8")
    assert readme.startswith("# ClaudeForge — Reference implementation\n")
    assert "NO-GO" in readme
    assert "not-run" in readme
    assert "conventional checklist" in readme
    assert "SYN-GRANT-001" not in readme
    assert "SYN-GRANT-001" not in architecture
    assert SECRET_MATERIAL not in readme
    assert SECRET_MATERIAL not in architecture
    for name in ("sketch-architecture", "sketch-permissions"):
        assert f"diagrams/{name}.svg" in architecture
        assert (ROOT / "docs" / "diagrams" / f"{name}.svg").is_file()
    assert importlib.util.find_spec("claude_agent_sdk") is None
