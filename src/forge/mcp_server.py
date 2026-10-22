"""Authenticated MCP server for the delivery kit. The test transport is in-process ASGI."""

import json

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.settings import AuthSettings
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from pydantic import AnyHttpUrl

from forge.auth import LabAccessToken, actor_from_access, issue
from forge.errors import LabError
from forge.store import Store
from forge.tools import (
    decide_release,
    read_engagement,
    read_secret,
    record_change,
    record_discovery,
    record_release,
    record_spec,
    request_release,
    run_verification,
)


class FixtureVerifier:
    async def verify_token(self, token: str) -> LabAccessToken | None:
        return issue(token)


def create_mcp(store: Store) -> FastMCP:
    server = FastMCP(
        "claudeforge-delivery",
        instructions="Synthetic delivery tools. Tokens are fixtures and no customer system is connected.",
        auth=AuthSettings(
            issuer_url=AnyHttpUrl("https://auth.example.invalid"),
            resource_server_url=AnyHttpUrl("http://claudeforge.local/mcp"),
            required_scopes=[],
        ),
        token_verifier=FixtureVerifier(),
        json_response=True,
        stateless_http=True,
    )

    def actor():
        access = get_access_token()
        if not isinstance(access, LabAccessToken):
            raise ToolError("authentication required")
        return actor_from_access(access)

    def guard(fn):
        try:
            return json.dumps(fn())
        except LabError as exc:
            raise ToolError(exc.message) from exc

    @server.tool(name="read_engagement")
    def read_engagement_tool(engagement_id: str) -> str:
        """Read one synthetic engagement in the caller tenant."""
        return guard(lambda: read_engagement(actor(), store, engagement_id))

    @server.tool(name="record_discovery")
    def record_discovery_tool(engagement_id: str, note: str) -> str:
        """Record a discovery note."""
        return guard(lambda: record_discovery(actor(), store, engagement_id, note))

    @server.tool(name="record_spec")
    def record_spec_tool(engagement_id: str, spec_id: str, text: str) -> str:
        """Record a specification."""
        return guard(lambda: record_spec(actor(), store, engagement_id, spec_id, text))

    @server.tool(name="record_change")
    def record_change_tool(engagement_id: str, summary: str) -> str:
        """Record the implementation summary."""
        return guard(lambda: record_change(actor(), store, engagement_id, summary))

    @server.tool(name="run_verification")
    def run_verification_tool(engagement_id: str) -> str:
        """Run the in-process checkout checks."""
        return guard(lambda: run_verification(actor(), store, engagement_id))

    @server.tool(name="request_release")
    def request_release_tool(engagement_id: str) -> str:
        """Open a release request after verification."""
        return guard(lambda: request_release(actor(), store, engagement_id))

    @server.tool(name="decide_release")
    def decide_release_tool(release_id: str, decision: str) -> str:
        """Approve or reject. The requester cannot decide."""
        return guard(lambda: decide_release(actor(), store, release_id, decision))

    @server.tool(name="record_release")
    def record_release_tool(release_id: str) -> str:
        """Record the exercise release after approval. Production stays undeployed."""
        return guard(lambda: record_release(actor(), store, release_id))

    @server.tool(name="read_secret")
    def read_secret_tool(name: str) -> str:
        """Denied for every token. The secret value is not returned."""
        return guard(lambda: read_secret(actor(), name))

    return server
