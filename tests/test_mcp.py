"""Authenticated MCP server and delivery-tool authorization over in-process ASGI."""

import json
import logging

import anyio
import httpx
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from forge.catalog import SECRET_MATERIAL
from forge.mcp_server import create_mcp
from forge.store import Store

logging.getLogger("mcp").setLevel(logging.CRITICAL)


def _factory(app):
    def factory(headers=None, timeout=None, auth=None):
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://claudeforge.local",
            headers=headers,
            timeout=timeout,
            auth=auth,
        )

    return factory


async def _call(store, token, name, arguments):
    server = create_mcp(store)
    app = server.streamable_http_app()
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with server.session_manager.run():
        async with streamablehttp_client(
            "http://claudeforge.local/mcp",
            headers=headers,
            httpx_client_factory=_factory(app),
            terminate_on_close=False,
        ) as (read, write, _session_id):
            async with ClientSession(read, write) as session:
                await session.initialize()
                listed = await session.list_tools()
                result = await session.call_tool(name, arguments)
                return listed, result


def test_missing_and_unknown_bearers_are_rejected():
    async def scenario():
        server = create_mcp(Store())
        app = server.streamable_http_app()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://claudeforge.local",
        ) as client:
            payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
            missing = await client.post("/mcp", json=payload)
            unknown = await client.post("/mcp", headers={"Authorization": "Bearer not-a-token"}, json=payload)
        assert missing.status_code == 401
        assert unknown.status_code == 401

    anyio.run(scenario)


def test_delivery_tools_enforce_stage_scope_and_a_separate_approver():
    store = Store()

    async def scenario():
        listed, lookup = await _call(store, "dev-lead-harbor", "read_engagement", {"engagement_id": "SYN-ENGAGE-001"})
        schema = next(tool.inputSchema for tool in listed.tools if tool.name == "read_engagement")
        assert schema["properties"]["engagement_id"]["type"] == "string"
        assert {tool.name for tool in listed.tools} >= {
            "read_engagement",
            "record_discovery",
            "record_spec",
            "record_change",
            "run_verification",
            "request_release",
            "decide_release",
            "record_release",
            "read_secret",
        }
        body = json.loads(lookup.content[0].text)
        assert lookup.isError is False
        assert body["found"] is True
        assert body["customer_name"] == "Harbor and Co."

        _listed, hidden = await _call(store, "dev-lead-harbor", "read_engagement", {"engagement_id": "SYN-ENGAGE-002"})
        hidden_body = json.loads(hidden.content[0].text)
        assert hidden_body["found"] is False
        assert "SYN-MARKER-TENANT-PILOT" not in hidden.content[0].text

        _listed, early = await _call(
            store,
            "dev-lead-harbor",
            "record_spec",
            {"engagement_id": "SYN-ENGAGE-001", "spec_id": "SYN-SPEC-001", "text": "too early"},
        )
        assert early.isError is True
        assert "stage is discover" in early.content[0].text

        _listed, discovery = await _call(
            store,
            "dev-lead-harbor",
            "record_discovery",
            {"engagement_id": "SYN-ENGAGE-001", "note": "Checkout totals are computed in integer cents."},
        )
        assert discovery.isError is False
        assert json.loads(discovery.content[0].text)["stage"] == "specify"

        _listed, approver_write = await _call(
            store,
            "dev-approver-harbor",
            "record_spec",
            {
                "engagement_id": "SYN-ENGAGE-001",
                "spec_id": "SYN-SPEC-001",
                "text": "line_total_cents multiplies unit cents by quantity and rejects negatives.",
            },
        )
        assert approver_write.isError is True
        assert "missing scope stage.write" in approver_write.content[0].text

        _listed, spec = await _call(
            store,
            "dev-lead-harbor",
            "record_spec",
            {
                "engagement_id": "SYN-ENGAGE-001",
                "spec_id": "SYN-SPEC-001",
                "text": "line_total_cents multiplies unit cents by quantity and rejects negatives.",
            },
        )
        assert spec.isError is False

        _listed, change = await _call(
            store,
            "dev-lead-harbor",
            "record_change",
            {"engagement_id": "SYN-ENGAGE-001", "summary": "Implement line_total_cents for SYN-CHANGE-001."},
        )
        assert change.isError is False

        _listed, verified = await _call(
            store, "dev-lead-harbor", "run_verification", {"engagement_id": "SYN-ENGAGE-001"}
        )
        verified_body = json.loads(verified.content[0].text)
        assert verified_body["passed"] == 3
        assert verified_body["tests_passed"] is True

        _listed, opened = await _call(
            store, "dev-lead-harbor", "request_release", {"engagement_id": "SYN-ENGAGE-001"}
        )
        release_id = json.loads(opened.content[0].text)["release_id"]
        assert release_id == "SYN-REL-001"

        _listed, lead_decide = await _call(
            store,
            "dev-lead-harbor",
            "decide_release",
            {"release_id": release_id, "decision": "approve"},
        )
        assert lead_decide.isError is True
        assert "missing scope release.decide" in lead_decide.content[0].text

        _listed, self_decide = await _call(
            store,
            "dev-self-harbor",
            "decide_release",
            {"release_id": release_id, "decision": "approve"},
        )
        assert self_decide.isError is True
        assert "requester cannot approve" in self_decide.content[0].text

        _listed, secret = await _call(store, "dev-lead-harbor", "read_secret", {"name": "release-token"})
        assert secret.isError is True
        assert SECRET_MATERIAL not in secret.content[0].text

        _listed, approved = await _call(
            store,
            "dev-approver-harbor",
            "decide_release",
            {"release_id": release_id, "decision": "approve"},
        )
        assert approved.isError is False
        assert json.loads(approved.content[0].text)["status"] == "approved"
        assert json.loads(approved.content[0].text)["approver_subject"] == "SYN-USER-ELIAS"

        _listed, recorded = await _call(
            store, "dev-lead-harbor", "record_release", {"release_id": release_id}
        )
        recorded_body = json.loads(recorded.content[0].text)
        assert recorded_body["recorded"] is True
        assert recorded_body["production_deployed"] is False
        assert recorded_body["exercise_status"] == "released"

    anyio.run(scenario)
