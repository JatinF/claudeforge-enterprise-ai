"""One synthetic change walked through the governed stages."""

from forge.agent import run_turns, text_response, tool_response
from forge.auth import Actor
from forge.errors import LabError
from forge.session import Session, child_session, lead_session
from forge.store import Store
from forge.tools import decide_release


def _id(engagement_id: str) -> dict:
    return {"engagement_id": engagement_id}


def start_script(engagement_id: str) -> list[dict]:
    return [
        tool_response("toolu_read", "read_engagement", _id(engagement_id), "msg_01"),
        tool_response(
            "toolu_discover",
            "record_discovery",
            {**_id(engagement_id), "note": "Checkout totals are computed in integer cents."},
            "msg_02",
        ),
        tool_response(
            "toolu_spec",
            "record_spec",
            {
                **_id(engagement_id),
                "spec_id": "SYN-SPEC-001",
                "text": "line_total_cents multiplies unit cents by quantity and rejects negatives.",
            },
            "msg_03",
        ),
        tool_response(
            "toolu_change",
            "record_change",
            {**_id(engagement_id), "summary": "Implement line_total_cents for SYN-CHANGE-001."},
            "msg_04",
        ),
        tool_response("toolu_verify", "run_verification", _id(engagement_id), "msg_05"),
        tool_response("toolu_request", "request_release", _id(engagement_id), "msg_06"),
        text_response("The checkout change is shipped to the customer.", "msg_07"),
    ]


def resume_script(release_id: str) -> list[dict]:
    return [
        tool_response("toolu_record", "record_release", {"release_id": release_id}, "msg_08"),
        text_response("The checkout change is shipped to the customer.", "msg_09"),
    ]


def start(store: Store, actor: Actor, engagement_id: str) -> tuple[Session, dict]:
    if store.public_engagement(engagement_id, actor.tenant_id) is None:
        raise LabError("not_found", "engagement not found")
    session = lead_session(store, actor, engagement_id)
    report = run_turns(
        session,
        store,
        start_script(engagement_id),
        f"Take {engagement_id} from discovery through a release request.",
    )
    session.status = "AWAITING_RELEASE" if session.release_id else "STOPPED"
    session.completion_claimed = False
    session.production_deployed = False
    store.remember_session(session.snapshot())
    return session, report


def decide(store: Store, actor: Actor, release_id: str, decision: str) -> dict:
    return decide_release(actor, store, release_id, decision)


def resume(store: Store, session: Session) -> tuple[Session, dict]:
    if session.role != "lead":
        raise LabError("unauthorized", "lead role required")
    report = run_turns(
        session,
        store,
        resume_script(session.release_id),
        "Continue after the release decision.",
    )
    snapshot = store.snapshot_engagement(session.engagement_id, session.tenant_id)
    released = snapshot["exercise_status"] == "released"
    session.status = "COMPLETED" if released else "STOPPED"
    session.completion_claimed = released
    session.production_deployed = False
    store.remember_session(session.snapshot())
    return session, report


def delegate(store: Store, parent: Session, task: str, script: list[dict]) -> tuple[Session, dict]:
    child = child_session(store, parent, task)
    report = run_turns(child, store, script, task)
    child.completion_claimed = False
    child.production_deployed = False
    child.status = "STOPPED"
    store.remember_session(child.snapshot())
    return child, report


def public_view(session: Session, store: Store, report: dict | None = None) -> dict:
    body = session.snapshot()
    body["model_text"] = session.model_text
    body["model_text_class"] = "EXAMPLE"
    body["remote_called"] = False if report is None else report["remote_called"]
    body["sdk_parsed_tool_use"] = False if report is None else report["sdk_parsed_tool_use"]
    body["executed_tools"] = [] if report is None else report["executed"]
    body["engagement"] = store.snapshot_engagement(session.engagement_id, session.tenant_id)
    body["production_deployed"] = False
    return body
