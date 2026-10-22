"""Stage-scoped permission order. The Claude Agent SDK process is not started."""

import pytest

from forge.auth import actor_from_token
from forge.errors import LabError
from forge.permissions import evaluate
from forge.session import child_session, lead_session
from forge.store import Store


def test_deny_rules_win_over_bypass_and_auto_is_not_run():
    store = Store()
    session = lead_session(store, actor_from_token("dev-lead-harbor"), "SYN-ENGAGE-001")
    called = {"count": 0}

    def callback(_name, _payload):
        called["count"] += 1
        return True

    secret = evaluate(
        "read_secret",
        {"name": "release-token"},
        mode="bypassPermissions",
        allowed_tools=session.allowed_tools,
        disallowed_tools=session.disallowed_tools,
        ask_rules=session.ask_rules,
        can_use_tool=callback,
    )
    assert secret.effect == "deny"
    assert secret.step == "deny_rules"
    assert secret.callback_invoked is False
    assert called["count"] == 0

    with pytest.raises(LabError) as exc:
        session.set_mode("auto")
    assert exc.value.message == "auto mode is not-run"


def test_dontask_denies_record_release_without_a_callback():
    store = Store()
    session = lead_session(store, actor_from_token("dev-lead-harbor"), "SYN-ENGAGE-001")
    session.set_mode("dontAsk")
    called = {"count": 0}

    def callback(_name, _payload):
        called["count"] += 1
        return True

    decision = evaluate(
        "record_release",
        {"release_id": "SYN-REL-001"},
        mode=session.mode,
        allowed_tools=session.allowed_tools,
        disallowed_tools=session.disallowed_tools,
        ask_rules=session.ask_rules,
        can_use_tool=callback,
    )
    assert decision.effect == "deny"
    assert decision.step == "ask_rules"
    assert decision.callback_invoked is False
    assert called["count"] == 0


def test_child_session_cannot_widen_and_keeps_the_parent_engagement():
    store = Store()
    parent = lead_session(store, actor_from_token("dev-lead-harbor"), "SYN-ENGAGE-001")
    child = child_session(store, parent, "Read the engagement and stop.")
    assert child.mode == "dontAsk"
    assert child.tenant_id == "tenant-harbor"
    assert child.context["engagement_id"] == "SYN-ENGAGE-001"
    assert child.can_widen is False
    with pytest.raises(LabError) as exc:
        child.set_mode("bypassPermissions")
    assert exc.value.message == "child session cannot widen permissions"
    with pytest.raises(LabError):
        child.set_mode("acceptEdits")
