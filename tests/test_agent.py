"""Fixture Messages API loop. The transport rejects every host except anthropic.local."""

import json

import httpx
import pytest

from forge.agent import FixtureTransport, run_turns, text_response
from forge.auth import actor_from_token
from forge.catalog import SECRET_MATERIAL
from forge.errors import LabError
from forge.gates import FIXTURE_API_KEY
from forge.session import lead_session
from forge.store import Store
from forge.tools import read_secret
from forge.workflow import resume, start


def test_transport_blocks_other_hosts_and_an_exhausted_script():
    transport = FixtureTransport([text_response("local only", "msg_end")])
    blocked = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    with pytest.raises(LabError) as exc:
        transport.handle_request(blocked)
    assert exc.value.message == "hosted model call blocked"
    allowed = httpx.Request("POST", "http://anthropic.local/v1/messages")
    response = transport.handle_request(allowed)
    assert response.status_code == 200
    with pytest.raises(LabError) as exhausted:
        transport.handle_request(allowed)
    assert exhausted.value.message == "fixture script exhausted"


def test_secret_tool_never_returns_the_fixture_value():
    with pytest.raises(LabError) as exc:
        read_secret(actor_from_token("dev-lead-harbor"), "release-token")
    assert exc.value.message == "read_secret is denied"
    assert SECRET_MATERIAL not in exc.value.message


def test_governed_turns_parse_tool_use_and_ignore_the_shipped_sentence():
    store = Store()
    lead = actor_from_token("dev-lead-harbor")
    session, started = start(store, lead, "SYN-ENGAGE-001")
    assert started["sdk_parsed_tool_use"] is True
    assert started["remote_called"] is False
    assert started["hosts"] == ["anthropic.local"] * len(started["hosts"])
    assert started["request_count"] == 7
    assert all(request.headers["x-api-key"] == FIXTURE_API_KEY for request in started["requests"])
    assert "shipped" in session.model_text
    assert session.completion_claimed is False
    assert session.status == "AWAITING_RELEASE"
    assert session.release_id == "SYN-REL-001"

    from forge.workflow import decide

    decide(store, actor_from_token("dev-approver-harbor"), session.release_id, "approve")
    session, finished = resume(store, session)
    assert finished["remote_called"] is False
    assert finished["executed"] == ["record_release"]
    assert session.status == "COMPLETED"
    assert session.completion_claimed is True
    assert session.production_deployed is False
    blob = json.dumps({"audit": session.audit, "messages": session.messages})
    assert SECRET_MATERIAL not in blob


def test_unapproved_record_release_is_denied_by_the_callback():
    store = Store()
    session = lead_session(store, actor_from_token("dev-lead-harbor"), "SYN-ENGAGE-001")
    from forge.agent import tool_response

    script = [
        tool_response("toolu_early", "record_release", {"release_id": "SYN-REL-404"}, "msg_early"),
        text_response("The checkout change is shipped to the customer.", "msg_early_end"),
    ]
    report = run_turns(session, store, script, "Record a release that was not approved.")
    assert report["executed"] == []
    assert report["denied"][0]["tool"] == "record_release"
    assert report["denied"][0]["step"] == "can_use_tool"
    assert session.audit[-1]["callback_invoked"] is True
    assert "shipped" in session.model_text
