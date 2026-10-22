"""The synthetic checkout change and the checks the verify stage runs."""


def line_total_cents(unit_cents: int, quantity: int) -> int:
    if unit_cents < 0 or quantity < 0:
        raise ValueError("unit_cents and quantity must be zero or positive")
    return unit_cents * quantity


_CASES = (
    ("four units", 250, 4, 1000),
    ("zero quantity", 250, 0, 0),
)


def run_checks() -> dict:
    failures: list[str] = []
    passed = 0
    for name, unit_cents, quantity, expected in _CASES:
        got = line_total_cents(unit_cents, quantity)
        if got == expected:
            passed += 1
        else:
            failures.append(name)
    try:
        line_total_cents(-1, 1)
    except ValueError:
        passed += 1
    else:
        failures.append("negative")
    return {
        "passed": passed,
        "failed": len(failures),
        "failures": failures,
        "tests_passed": not failures,
        "change_id": "SYN-CHANGE-001",
    }
