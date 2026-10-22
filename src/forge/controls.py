"""Conventional and governed release claims for the same change.

The conventional claim is a model of an ungated checklist. The HTTP API does
not expose it. The governed claim is the rule the kit enforces.
"""


def conventional_ship_claim(*, tests_passed: bool, approved: bool) -> dict:
    del tests_passed, approved
    return {
        "control": "conventional",
        "shipped_claimed": True,
        "tests_checked": False,
        "approval_checked": False,
    }


def governed_ship_claim(*, tests_passed: bool, approved: bool) -> dict:
    return {
        "control": "governed",
        "shipped_claimed": bool(tests_passed and approved),
        "tests_checked": True,
        "approval_checked": True,
    }


def baseline_gaps() -> list[str]:
    return ["tests_checked", "approval_checked", "stage_order"]
