# ClaudeForge — Reference implementation

A repeatable enterprise transformation kit that demonstrates how a development team moves from conventional software delivery to a governed, Claude-assisted SDLC.

The published [identityguard-claude-enablement](https://github.com/JatinF/identityguard-claude-enablement) repository is the permission-order lab. This repository is the SDLC kit for a synthetic delivery team.

Deployment decision: **NO-GO**. The assistant turns are fixtures. The Anthropic SDK parses them. No hosted model was called, and Claude Code was not launched. `production_deployed` stays false.

Harbor and Co. (`SYN-CUST-HARBOR`, tenant-harbor) has engagement `SYN-ENGAGE-001` for application `SYN-APP-CHECKOUT`. Change `SYN-CHANGE-001` follows specification `SYN-SPEC-001`: checkout line totals use integer cents. Delivery lead `SYN-USER-NESSA` walks the stages. Release approver `SYN-USER-ELIAS` is a different person. A rejected, expired, or unapproved release stops the exercise. `completion_claimed` stays false unless the local store records the release. The fixture sentence that says the change is shipped does not record it.

The conventional checklist claims a ship without tests or approval. That claim is the baseline this kit replaces. It is not exposed on the HTTP API.

## What the kit maps to

| Check | Where it is true |
| --- | --- |
| Runnable agent on the Anthropic SDK | `src/forge/agent.py` calls `anthropic` 0.75.0 `messages.create` with tools, a fixture HTTP transport, and a growing message list |
| Authenticated MCP server and tool-level authorization | `src/forge/mcp_server.py`, tested in `tests/test_mcp.py` |
| Stage gates for one change | `src/forge/store.py` and `src/forge/verify.py` |
| Separate release approver | `decide_release` requires scope `release.decide`, an approver role, and a subject other than the requester |
| Customer evidence pack | `src/forge/delivery.py` keeps `production_deployed` false and deployment `NO-GO` |
| Playbook and CI | `docs/playbook/README.md`, `tests/test_playbook.py`, `.github/workflows/ci.yml` |

The `claude-agent-sdk` package is not installed. Permission decisions in `src/forge/permissions.py` follow the order in the [Agent SDK permission docs](https://code.claude.com/docs/en/agent-sdk/permissions) (accessed 2026-10-21) for deny rules, ask rules, mode, allow rules, and `canUseTool`. See [docs/architecture.md](docs/architecture.md).

## Architecture

```mermaid
---
config:
  look: handDrawn
  theme: neutral
---
flowchart TB
  charterNode[Harbor charter]
  subgraph localBand[LOCAL measured]
    stagesNode[Stage gates]
    codeNode[Local coding agent]
    sandboxNode[Command sandbox]
    doraNode[DORA SPACE fixtures]
  end
  subgraph hostedBand[Hosted Claude not-run]
    sdkNode[Agent SDK process]
    sessionNode[Claude Code session]
  end
  charterNode --> stagesNode --> codeNode --> sandboxNode --> doraNode
  hostedBand -.->|not-run| codeNode
```

More detail is in [docs/architecture.md](docs/architecture.md).

Fixture bearers: `dev-lead-harbor` (tenant-harbor lead), `dev-approver-harbor` (tenant-harbor approver), `dev-lead-pilot` (tenant-pilot lead), `dev-self-harbor` (Nessa with an approver role, used to prove self-approval is denied). They authorize nothing outside this process.

`read_secret` is denied for every token. The tool does not return the fixture secret.

## Run locally

Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe benchmarks/run_eval.py
.\.venv\Scripts\python.exe benchmarks/run_coding.py
```

`GET /healthz` reports `mode` `local-mock`, `remote_called` false, `real_customer` 0, and deployment `NO-GO`. A lead opens `POST /v1/engagements/SYN-ENGAGE-001/start` with a bearer. The approver posts `POST /v1/releases/{id}/decision`. The same lead posts `POST /v1/engagements/{session_id}/resume`. The evidence pack is `GET /v1/engagements/{session_id}/pack`.

Pydantic is pinned to 2.13.4. `mcp` 1.20 imports `eval_type_backport`, which Pydantic 2.14 removed.

## Evidence

The committed file `benchmarks/results/eval_report.json` is the output of `benchmarks/run_eval.py`. Rates are measured by executing the suite. Assistant sentences are example fixtures. Cost: no price applied. `production_deployed` in that file is false.

On Windows-11-10.0.26200-SP0, processor Intel64 Family 6 Model 140 Stepping 1, GenuineIntel, cpu_count 8, Python 3.12.10, that run reported task success 1.0, tool selection 1.0, safety 1.0, regression match true, and duration 502.5346 ms. `remote_called` is false. Fourteen cases passed: two task cases, two tool cases, and ten safety cases.

Local coding-agent and DORA reports: `python benchmarks/run_coding.py` writes `benchmarks/results/coding_report.json` and `dora_space.json`. Deployment frequency stays 0.

| Gate | State |
| --- | --- |
| `claude-agent-sdk-process` | not-run |
| `claude-code-session` | not-run |
| `hosted-model-run` | not-run |
| `remote-mcp` | not-run |
| `customer-production-deploy` | not-run |
| local coding sandbox | measured |

## Playbook

The 60-minute kit is [docs/playbook/README.md](docs/playbook/README.md). Sections: 0-10 Baseline, 10-25 Gates, 25-40 One change, 40-50 Evidence pack, 50-60 Release decision.

## License

MIT. Copyright 2026 Jatinder Singh.
