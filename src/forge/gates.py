"""External systems this kit does not execute."""

DEPLOYMENT_DECISION = "NO-GO"
MCP_SERVER_NAME = "claudeforge"
MODEL_NAME = "claude-sonnet-4-5"
FIXTURE_BASE_URL = "http://anthropic.local"
FIXTURE_API_KEY = "fixture-not-a-secret"

GATES = {
    "claude-agent-sdk-process": "not-run",
    "claude-code-session": "not-run",
    "hosted-model-run": "not-run",
    "remote-mcp": "not-run",
    "customer-production-deploy": "not-run",
}
