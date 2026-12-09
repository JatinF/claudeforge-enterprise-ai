# Architecture

This is a reference implementation. The processes below run in one Python process. Deployment decision: **NO-GO**.

![View of one governed change: stage gates, coding agent, MCP server, command sandbox, separate release approver, evidence, and what was not run.](diagrams/sketch-architecture.svg)

![Permission order for one tool call, as implemented in src/forge/permissions.py.](diagrams/sketch-permissions.svg)


| Piece | What it does here | What it does not do |
| --- | --- | --- |
| Stage machine | Moves `SYN-ENGAGE-001` through discover, specify, implement, verify, review, and release | Skip a stage |
| `line_total_cents` | Multiplies integer cents during verify | Call a customer checkout service |
| `anthropic` 0.75.0 `messages.create` | Parses fixture tool-use responses and keeps the message list | Call `api.anthropic.com` |
| Permission check | Deny rules, then ask rules, then the mode, then allow rules, then a callback | Run the `claude-agent-sdk` package |
| MCP server | FastMCP 1.20 with a fixture bearer verifier and typed delivery tools | Listen on a public host |
| Release gate | A different subject must approve before `record_release` | Deploy the customer application |
| Child session | Copies the engagement and tenant, then stays on `dontAsk` | Request or record a release |
| Evidence pack | Records verification, gates, and `production_deployed` false | Treat a fixture sentence as a production deploy |
| Playbook | Five timed sections executed by pytest | Launch Claude Code |

The published [identityguard-claude-enablement](https://github.com/JatinF/identityguard-claude-enablement) repository is the permission-order lab. This repository is the SDLC kit.

Synthetic people in this kit are delivery lead `SYN-USER-NESSA` (tenant-harbor) and release approver `SYN-USER-ELIAS`. The other tenant is tenant-pilot, lead `SYN-USER-PRIYA`, engagement `SYN-ENGAGE-002`. Harbor responses do not include that engagement's marker.

Fixture bearers are `dev-lead-harbor`, `dev-approver-harbor`, `dev-lead-pilot`, and `dev-self-harbor`. They authorize nothing outside the process. `dev-self-harbor` is Nessa with an approver role and is used to prove self-approval is denied.

## Permission check

`src/forge/permissions.py` applies this order:

1. An optional hook callable. The default hook runtime is not-run. A passed callable is a local stand-in.
2. Deny rules, including when the mode is `bypassPermissions`. `read_secret` and `decide_release` are removed from the lead offer.
3. Ask rules. `record_release` is an ask. `dontAsk` denies it and does not call the callback. Other modes call the callback with the tool input.
4. Permission mode. `bypassPermissions` allows a tool that was not denied and was not an ask. `auto` is rejected as not-run.
5. Allow rules, including a read of the current engagement.
6. `canUseTool`. The default callback allows `record_release` only when the store says that release is approved, unexpired, verified, and reviewed, and the caller is the lead rather than the approver.

A child session cannot set `bypassPermissions` or `acceptEdits`. This is a stage-scoped check. It does not start a Claude Agent SDK process. The order follows the [Agent SDK permission docs](https://code.claude.com/docs/en/agent-sdk/permissions) accessed 2026-10-21, without that package's process or hook runtime.

## Gates

| Gate | State |
| --- | --- |
| `claude-agent-sdk-process` | not-run |
| `claude-code-session` | not-run |
| `hosted-model-run` | not-run |
| `remote-mcp` | not-run |
| `customer-production-deploy` | not-run |

Pydantic is pinned to 2.13.4 because `mcp` 1.20 imports `eval_type_backport` from Pydantic internals, and Pydantic 2.14 removed that function.

Cost: no price applied. Token counts inside fixture responses are example fields the SDK parsed. They are not a bill.
