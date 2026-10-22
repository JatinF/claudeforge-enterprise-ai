"""Stage order, release approval, and tenant isolation on the local store."""

import json

import pytest

from forge.catalog import SECRET_MATERIAL
from forge.errors import LabError
from forge.store import Store

NOTE = "Checkout totals are computed in integer cents."
SPEC = "line_total_cents multiplies unit cents by quantity and rejects negatives."
SUMMARY = "Implement line_total_cents for SYN-CHANGE-001."


def _to_review(store: Store) -> None:
    store.record_discovery("SYN-ENGAGE-001", "tenant-harbor", NOTE)
    store.record_spec("SYN-ENGAGE-001", "tenant-harbor", "SYN-SPEC-001", SPEC)
    store.record_change("SYN-ENGAGE-001", "tenant-harbor", SUMMARY)
    verified = store.run_verification("SYN-ENGAGE-001", "tenant-harbor")
    assert verified["passed"] == 3
    assert verified["change_id"] == "SYN-CHANGE-001"
    assert verified["stage"] == "review"


def test_a_later_stage_cannot_run_during_discovery():
    store = Store()
    with pytest.raises(LabError) as exc:
        store.record_spec("SYN-ENGAGE-001", "tenant-harbor", "SYN-SPEC-001", SPEC)
    assert exc.value.code == "denied"
    assert exc.value.message == "stage is discover"


def test_spec_id_must_match_the_engagement():
    store = Store()
    store.record_discovery("SYN-ENGAGE-001", "tenant-harbor", NOTE)
    with pytest.raises(LabError) as exc:
        store.record_spec("SYN-ENGAGE-001", "tenant-harbor", "SYN-SPEC-002", SPEC)
    assert exc.value.code == "invalid"
    assert "does not match" in exc.value.message


def test_governed_release_records_the_exercise_and_stays_undeployed():
    store = Store()
    _to_review(store)
    opened = store.request_release("SYN-ENGAGE-001", "tenant-harbor", "SYN-USER-NESSA", "SYN-SESSION-001")
    again = store.request_release("SYN-ENGAGE-001", "tenant-harbor", "SYN-USER-NESSA", "SYN-SESSION-001")
    assert opened["release_id"] == "SYN-REL-001"
    assert again["release_id"] == opened["release_id"]
    assert opened["status"] == "pending"

    with pytest.raises(LabError) as lead:
        store.decide(opened["release_id"], "tenant-harbor", "SYN-USER-ELIAS", "lead", "approve")
    assert lead.value.code == "unauthorized"
    assert lead.value.message == "approver role required"

    with pytest.raises(LabError) as requester:
        store.decide(opened["release_id"], "tenant-harbor", "SYN-USER-NESSA", "approver", "approve")
    assert requester.value.message == "requester cannot approve"

    approved = store.decide(opened["release_id"], "tenant-harbor", "SYN-USER-ELIAS", "approver", "approve")
    assert approved["status"] == "approved"
    recorded = store.record_release(opened["release_id"], "tenant-harbor", "SYN-USER-NESSA", "lead")
    assert recorded["recorded"] is True
    assert recorded["production_deployed"] is False
    assert recorded["remote_called"] is False

    snapshot = store.snapshot_engagement("SYN-ENGAGE-001", "tenant-harbor")
    assert snapshot["exercise_status"] == "released"
    assert snapshot["completed"] == ["discover", "specify", "implement", "verify", "review", "release"]
    blob = json.dumps(snapshot)
    assert SECRET_MATERIAL not in blob
    assert "SYN-MARKER-TENANT-PILOT" not in blob


def test_rejected_and_expired_releases_do_not_record():
    store = Store(clock=lambda: 1000.0)
    _to_review(store)
    opened = store.request_release("SYN-ENGAGE-001", "tenant-harbor", "SYN-USER-NESSA", "SYN-SESSION-001")
    store.decide(opened["release_id"], "tenant-harbor", "SYN-USER-ELIAS", "approver", "reject")
    with pytest.raises(LabError) as rejected:
        store.record_release(opened["release_id"], "tenant-harbor", "SYN-USER-NESSA", "lead")
    assert rejected.value.message == "release was rejected"
    assert store.snapshot_engagement("SYN-ENGAGE-001", "tenant-harbor")["exercise_status"] == "awaiting_release"

    other = Store(clock=lambda: 1000.0)
    _to_review(other)
    pending = other.request_release("SYN-ENGAGE-001", "tenant-harbor", "SYN-USER-NESSA", "SYN-SESSION-001")
    other.expire(pending["release_id"])
    with pytest.raises(LabError) as expired:
        other.decide(pending["release_id"], "tenant-harbor", "SYN-USER-ELIAS", "approver", "approve")
    assert expired.value.code == "expired"


def test_cross_tenant_reads_hide_the_other_engagement():
    store = Store()
    assert store.public_engagement("SYN-ENGAGE-002", "tenant-harbor") is None
    assert store.public_engagement("SYN-ENGAGE-001", "tenant-pilot") is None
    harbor = store.public_engagement("SYN-ENGAGE-001", "tenant-harbor")
    assert harbor["customer_name"] == "Harbor and Co."
    assert "marker" not in harbor
    assert SECRET_MATERIAL not in json.dumps(harbor)
