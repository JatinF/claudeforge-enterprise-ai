"""HTTP kit. The conventional checklist is not a route."""

import json

from fastapi.testclient import TestClient

from forge.api.app import create_app
from forge.catalog import SECRET_MATERIAL


def _client():
    app = create_app()
    return app, TestClient(app)


def test_health_reports_the_local_mock_and_no_go():
    _app, client = _client()
    with client:
        response = client.get("/healthz")
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "ok"
    assert body["package"] == "claudeforge-enterprise-ai"
    assert body["version"] == "0.1.0"
    assert body["mode"] == "local-mock"
    assert body["remote_called"] is False
    assert body["real_customer"] == 0
    assert body["deployment_decision"] == "NO-GO"
    assert body["gates"]["customer-production-deploy"] == "not-run"
    assert body["gates"]["hosted-model-run"] == "not-run"
    assert "conventional" not in response.text


def test_missing_bearer_is_401_and_the_governed_flow_stays_undeployed():
    app, client = _client()
    with client:
        missing = client.post("/v1/engagements/SYN-ENGAGE-001/start")
        assert missing.status_code == 401
        unknown = client.post(
            "/v1/engagements/SYN-ENGAGE-001/start",
            headers={"Authorization": "Bearer not-a-token"},
        )
        assert unknown.status_code == 401

        started = client.post(
            "/v1/engagements/SYN-ENGAGE-001/start",
            headers={"Authorization": "Bearer dev-lead-harbor"},
        )
        assert started.status_code == 200
        body = started.json()
        assert body["status"] == "AWAITING_RELEASE"
        assert body["completion_claimed"] is False
        assert body["production_deployed"] is False
        assert body["remote_called"] is False
        assert body["sdk_parsed_tool_use"] is True
        assert body["model_text_class"] == "EXAMPLE"
        assert "shipped" in body["model_text"]
        assert body["executed_tools"] == [
            "read_engagement",
            "record_discovery",
            "record_spec",
            "record_change",
            "run_verification",
            "request_release",
        ]
        assert body["engagement"]["verification"]["passed"] == 3
        assert body["engagement"]["verification"]["tests_passed"] is True
        session_id = body["session_id"]
        release_id = body["release_id"]
        assert "conventional" not in started.text
        assert SECRET_MATERIAL not in started.text

        hidden = client.get(
            f"/v1/engagements/{session_id}",
            headers={"Authorization": "Bearer dev-lead-pilot"},
        )
        assert hidden.status_code == 404
        assert "Harbor" not in hidden.text
        assert "SYN-MARKER-TENANT-PILOT" not in hidden.text

        pilot_start = client.post(
            "/v1/engagements/SYN-ENGAGE-001/start",
            headers={"Authorization": "Bearer dev-lead-pilot"},
        )
        assert pilot_start.status_code == 404

        extra = client.post(
            f"/v1/releases/{release_id}/decision",
            headers={"Authorization": "Bearer dev-approver-harbor"},
            json={"decision": "approve", "note": "skip"},
        )
        assert extra.status_code == 422

        lead_decide = client.post(
            f"/v1/releases/{release_id}/decision",
            headers={"Authorization": "Bearer dev-lead-harbor"},
            json={"decision": "approve"},
        )
        assert lead_decide.status_code == 403
        assert lead_decide.json()["detail"] == "missing scope release.decide"

        self_decide = client.post(
            f"/v1/releases/{release_id}/decision",
            headers={"Authorization": "Bearer dev-self-harbor"},
            json={"decision": "approve"},
        )
        assert self_decide.status_code == 403
        assert self_decide.json()["detail"] == "requester cannot approve"

        approved = client.post(
            f"/v1/releases/{release_id}/decision",
            headers={"Authorization": "Bearer dev-approver-harbor"},
            json={"decision": "approve"},
        )
        assert approved.status_code == 200
        assert approved.json()["status"] == "approved"
        assert approved.json()["approver_subject"] == "SYN-USER-ELIAS"

        approver_resume = client.post(
            f"/v1/engagements/{session_id}/resume",
            headers={"Authorization": "Bearer dev-approver-harbor"},
        )
        assert approver_resume.status_code == 403
        assert approver_resume.json()["detail"] == "only the requesting lead can resume"

        resumed = client.post(
            f"/v1/engagements/{session_id}/resume",
            headers={"Authorization": "Bearer dev-lead-harbor"},
        )
        assert resumed.status_code == 200
        finished = resumed.json()
        assert finished["status"] == "COMPLETED"
        assert finished["completion_claimed"] is True
        assert finished["production_deployed"] is False
        assert finished["executed_tools"] == ["record_release"]

        pack = client.get(
            f"/v1/engagements/{session_id}/pack",
            headers={"Authorization": "Bearer dev-lead-harbor"},
        )
        assert pack.status_code == 200
        evidence = pack.json()
        assert evidence["deployment_decision"] == "NO-GO"
        assert evidence["production_deployed"] is False
        assert evidence["real_customer"] == 0
        assert evidence["completion_claimed"] is True
        assert evidence["customer_name"] == "Harbor and Co."
        assert evidence["gates"]["customer-production-deploy"] == "not-run"
        assert evidence["verification"]["passed"] == 3

        audit = client.get(
            f"/v1/audit/{session_id}",
            headers={"Authorization": "Bearer dev-lead-harbor"},
        )
        assert audit.status_code == 200
        combined = started.text + resumed.text + pack.text + audit.text
        assert SECRET_MATERIAL not in combined
        assert "conventional" not in combined
        assert "SYN-MARKER-TENANT-PILOT" not in combined

    assert app.state.store.snapshot_engagement("SYN-ENGAGE-001", "tenant-harbor")["exercise_status"] == "released"


def test_rejected_resume_does_not_claim_completion():
    _app, client = _client()
    with client:
        started = client.post(
            "/v1/engagements/SYN-ENGAGE-001/start",
            headers={"Authorization": "Bearer dev-lead-harbor"},
        )
        release_id = started.json()["release_id"]
        session_id = started.json()["session_id"]
        rejected = client.post(
            f"/v1/releases/{release_id}/decision",
            headers={"Authorization": "Bearer dev-approver-harbor"},
            json={"decision": "reject"},
        )
        assert rejected.json()["status"] == "rejected"
        resumed = client.post(
            f"/v1/engagements/{session_id}/resume",
            headers={"Authorization": "Bearer dev-lead-harbor"},
        )
        body = resumed.json()
        assert body["status"] == "STOPPED"
        assert body["completion_claimed"] is False
        assert body["production_deployed"] is False
        assert "shipped" in body["model_text"]
        assert SECRET_MATERIAL not in json.dumps(body)
