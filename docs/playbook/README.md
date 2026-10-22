# Transformation playbook

60-minute kit for this reference implementation. CI runs the checks in `tests/test_playbook.py`. A Claude Code session is not-run. The gate `claude-code-session` stays not-run.

Work in a checkout of this repository. Use Python 3.12 and `pip install -e ".[dev]"`. Do not point the exercises at a hosted model.

Controls this playbook keeps: conventional checklist, stage gates, authenticated MCP tools, separate release approver, customer evidence pack.

The customer is Harbor and Co. (`SYN-CUST-HARBOR`). The engagement is `SYN-ENGAGE-001` in tenant `tenant-harbor`. The application is `SYN-APP-CHECKOUT`. The change is `SYN-CHANGE-001`. The specification is `SYN-SPEC-001`: checkout line totals use integer cents. Delivery lead `SYN-USER-NESSA` requests the release. `SYN-USER-ELIAS` is a different person and the only approver for that request. Tenant `tenant-pilot` and engagement `SYN-ENGAGE-002` stay hidden from Harbor callers.

## 0-10 Baseline

Read the conventional checklist in `src/forge/controls.py`. `conventional_ship_claim` marks the change shipped without checking tests, without checking approval, and without checking stage order. That output is the baseline this kit replaces. It is not a procedure for skipping controls, and the HTTP API does not expose it.

Exit check: with tests failed and approval missing, the conventional claim says shipped and the governed claim does not.

## 10-25 Gates

Stage gates run in this order: discover, specify, implement, verify, review, release. A call that names a later stage while the engagement is still on an earlier stage is denied. The denial names the stage the engagement is actually on.

Authenticated MCP tools live on the in-process server `claudeforge-delivery`. A missing or unknown bearer on `POST /mcp` is 401. `read_secret` is denied for every token and does not return the fixture secret.

Exit check: recording a specification before discovery is denied because the stage is discover.

## 25-40 One change

Walk `SYN-CHANGE-001` with the lead token `dev-lead-harbor`.

`line_total_cents` multiplies unit cents by quantity. Four units at 250 cents total 1000 cents. A zero quantity totals 0. A negative unit price or quantity raises `ValueError`. The verify stage runs those three checks. `passed` is 3 when they succeed.

The fixture assistant may say the checkout change is shipped. `completion_claimed` stays false until `record_release` returns `recorded` true.

Exit check: verification reports `tests_passed` true and `passed` 3, and the release request is pending for a different approver.

## 40-50 Evidence pack

Build the customer evidence pack from `GET /v1/engagements/{session_id}/pack`. The pack includes the deployment decision, `production_deployed`, the external gates, the verification record, `completion_claimed`, and `real_customer`.

`production_deployed` is false. `real_customer` is 0. The deployment decision is NO-GO. `customer-production-deploy` stays not-run. Assistant sentences in the pack are example text.

Exit check: a completed local exercise still has `production_deployed` false.

## 50-60 Release decision

A separate release approver decides the request. `dev-lead-harbor` cannot decide: the lead token is missing scope `release.decide`. `dev-self-harbor` is Nessa with an approver role, and that token is denied with `requester cannot approve`. `dev-approver-harbor` is Elias. Approval moves the stage to release. Nessa then records the exercise release. A rejected or expired request stays unreleased, and `completion_claimed` stays false even if the fixture sentence says the change is shipped.

`customer-production-deploy` remains not-run. Recording the local exercise does not deploy Harbor and Co.

Exit check: CI is `.github/workflows/ci.yml` on `ubuntu-24.04` with Python 3.12, and `pytest` passes.
