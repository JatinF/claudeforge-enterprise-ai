"""Customer evidence pack for one synthetic engagement. Production stays NO-GO."""

from forge.gates import DEPLOYMENT_DECISION, GATES
from forge.session import Session
from forge.store import Store


def build_pack(session: Session, store: Store) -> dict:
    engagement = store.snapshot_engagement(session.engagement_id, session.tenant_id)
    return {
        "pack_id": f"SYN-PACK-{session.session_id.rsplit('-', 1)[-1]}",
        "engagement_id": session.engagement_id,
        "customer_id": engagement["customer_id"],
        "customer_name": engagement["customer_name"],
        "application_id": engagement["application_id"],
        "change_id": engagement["change_id"],
        "exercise_status": session.status,
        "completion_claimed": session.completion_claimed,
        "production_deployed": False,
        "deployment_decision": DEPLOYMENT_DECISION,
        "gates": dict(GATES),
        "completed_stages": list(engagement["completed"]),
        "verification": engagement["verification"],
        "release_id": session.release_id,
        "remote_called": False,
        "real_customer": 0,
        "model_text_class": "EXAMPLE",
    }
