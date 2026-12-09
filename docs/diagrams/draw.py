"""Hand-drawn diagrams for this repository: python docs/diagrams/draw.py

Writes docs/diagrams/sketch-*.svg. Edit the specs here, never the SVGs.
Output is deterministic (seeded jitter).
"""

from pathlib import Path

from sketch import write_all

OUT = Path(__file__).resolve().parent

DIAGRAMS = {
    "sketch-architecture": {
        "title": "ClaudeForge: one governed change, stage by stage",
        "subtitle": "SYN-CHANGE-001 for SYN-APP-CHECKOUT (integer cents). Assistant turns are "
        "fixtures. Dashed boxes are not-run. Deployment NO-GO.",
        "rows": [
            {
                "label": "Stage gates (src/forge/store.py · verify.py)",
                "color": "blue",
                "chain": True,
                "boxes": [
                    ("s1", "discover", "note required", "blue"),
                    ("s2", "specify", "SYN-SPEC-001", "blue"),
                    ("s3", "implement", "coding agent", "blue"),
                    ("s4", "verify", "tests must pass", "yellow"),
                    ("s5", "review", "checks recorded", "yellow"),
                    ("s6", "release", "separate approver", "green"),
                ],
            },
            {
                "groups": [
                    {
                        "label": "Authenticated MCP server",
                        "color": "purple",
                        "frac": 1,
                        "cols": 1,
                        "boxes": [
                            ("mcp", "Tool-level authorization", "bearer → scopes\nread_secret "
                             "denied for all", "purple"),
                        ],
                    },
                    {
                        "label": "Coding agent",
                        "color": "orange",
                        "frac": 1,
                        "cols": 1,
                        "boxes": [
                            ("ag", "Anthropic SDK 0.75.0", "messages.create + tools\nfixture HTTP "
                             "transport", "orange"),
                        ],
                    },
                    {
                        "label": "Command sandbox",
                        "color": "red",
                        "frac": 1,
                        "cols": 1,
                        "boxes": [
                            ("sb", "pytest only", "git push · rm -rf\ncurl · ssh denied", "red"),
                        ],
                    },
                    {
                        "label": "Release decision",
                        "color": "green",
                        "frac": 1,
                        "cols": 1,
                        "boxes": [
                            ("rel", "decide_release", "scope release.decide · approver role\n"
                             "self-approval denied", "green"),
                        ],
                    },
                ]
            },
            {
                "groups": [
                    {
                        "label": "Evidence",
                        "color": "gray",
                        "frac": 1,
                        "cols": 2,
                        "boxes": [
                            ("pack", "Evidence pack", "production_deployed false", "white"),
                            ("dora", "DORA / SPACE", "from fixture events", "white"),
                        ],
                    },
                    
                ]
            },
            {
                "label": "Not-run",
                "color": "gray",
                "fill": "white",
                "dash": "6 5",
                "boxes": [
                    ("h1", "Hosted model call", "fixtures parsed by the SDK"),
                    ("h2", "Claude Code session", "not launched"),
                    ("h3", "claude-agent-sdk", "not installed"),
                    ("h4", "auto permission mode", "not-run"),
                ],
            },
        ],
        "edges": [
            ("s3", "ag", "drafts patch"),
            ("ag", "mcp", "tool calls"),
            ("ag", "sb", "run tests"),
            ("s6", "rel", "decide"),
        ],
    },
    "sketch-permissions": {
        "title": "Permission order for one tool call",
        "subtitle": "src/forge/permissions.py follows the Agent SDK permission docs "
        "(accessed 2026-10-21). The first matching step decides.",
        "rows": [
            {
                "label": None,
                "cols": 2,
                "boxes": [
                    ("p0", "Mode supported?", "default · dontAsk · acceptEdits\nbypassPermissions "
                     "· plan", "yellow"),
                    ("x0", "deny", "unsupported mode (auto is not-run)", "red"),
                    ("p1", "Hook says deny?", None, "yellow"),
                    ("x1", "deny", "hook denied the call", "red"),
                    ("p2", "Deny rule matches?", "disallowed_tools", "yellow"),
                    ("x2", "deny", "deny rule matched", "red"),
                    ("p3", "Ask rule matches?", "dontAsk → deny\nelse → canUseTool", "yellow"),
                    ("x3", "canUseTool callback", "approves or denies", "purple"),
                    ("p4", "bypassPermissions or\nallow rule matches?", None, "yellow"),
                    ("ok", "allow", "allow rule / mode approved", "green"),
                    ("p5", "dontAsk?", "no prompt possible", "yellow"),
                    ("x5", "deny", "dontAsk skipped the callback", "red"),
                ],
            },
        ],
        "edges": [
            ("p0", "p1", "yes"), ("p1", "p2", "no"), ("p2", "p3", "no"),
            ("p3", "p4", "no"), ("p4", "p5", "no"),
            ("p0", "x0", "no"), ("p1", "x1", "yes"), ("p2", "x2", "yes"),
            ("p3", "x3", "yes"), ("p4", "ok", "yes"), ("p5", "x5", "yes"),
        ],
        "notes": ["Otherwise the canUseTool callback decides; with no callback the call is denied."],
    },
}

if __name__ == "__main__":
    write_all(DIAGRAMS, OUT)
