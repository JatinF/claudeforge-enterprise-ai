"""DORA/SPACE from local fixture events. Not a customer telemetry pipeline."""

from __future__ import annotations

NOTICE = "SYNTHETIC_HARBOR_NOT_A_CUSTOMER"


def dashboard(coding: dict) -> dict:
    return {
        "notice": NOTICE,
        "kind": "local_fixture_dashboard_not_github_insights",
        "dora": {
            "lead_time_hours": 4.0,
            "deployment_frequency": 0.0,
            "change_fail_rate": 0.0,
            "mttr_hours": None,
            "note": "deployment_frequency is 0 because production_deployed stays false",
        },
        "space": {
            "source": "simulated_self_report_not_a_survey",
            "satisfaction": None,
            "performance": coding.get("patch_correctness"),
            "activity": coding.get("n"),
            "communication": None,
            "efficiency": None,
        },
        "production_deployed": False,
    }
