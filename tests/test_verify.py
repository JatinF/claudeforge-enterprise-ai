"""The verify stage runs the checkout function. No customer system is called."""

import pytest

from forge.verify import line_total_cents, run_checks


def test_line_total_cents_covers_the_three_checkout_checks():
    assert line_total_cents(250, 4) == 1000
    assert line_total_cents(250, 0) == 0
    with pytest.raises(ValueError, match="zero or positive"):
        line_total_cents(-1, 1)
    with pytest.raises(ValueError, match="zero or positive"):
        line_total_cents(250, -1)


def test_run_checks_passes_three_cases_for_the_harbor_change():
    result = run_checks()
    assert result["passed"] == 3
    assert result["failed"] == 0
    assert result["failures"] == []
    assert result["tests_passed"] is True
    assert result["change_id"] == "SYN-CHANGE-001"
