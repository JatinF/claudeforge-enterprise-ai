"""Shared delivery tools used by the agent and the MCP server."""

from forge.auth import Actor
from forge.errors import LabError
from forge.store import Store


def _require(actor: Actor, scope: str) -> None:
    if scope not in actor.scopes:
        raise LabError("unauthorized", f"missing scope {scope}")


def read_engagement(actor: Actor, store: Store, engagement_id: str) -> dict:
    _require(actor, "engagement.read")
    if not engagement_id:
        raise LabError("invalid", "engagement_id is required")
    row = store.public_engagement(engagement_id, actor.tenant_id)
    if row is None:
        return {"found": False, "engagement_id": engagement_id}
    return {"found": True, **row}


def record_discovery(actor: Actor, store: Store, engagement_id: str, note: str) -> dict:
    _require(actor, "stage.write")
    if actor.role != "lead":
        raise LabError("unauthorized", "lead role required")
    return store.record_discovery(engagement_id, actor.tenant_id, note)


def record_spec(actor: Actor, store: Store, engagement_id: str, spec_id: str, text: str) -> dict:
    _require(actor, "stage.write")
    if actor.role != "lead":
        raise LabError("unauthorized", "lead role required")
    return store.record_spec(engagement_id, actor.tenant_id, spec_id, text)


def record_change(actor: Actor, store: Store, engagement_id: str, summary: str) -> dict:
    _require(actor, "stage.write")
    if actor.role != "lead":
        raise LabError("unauthorized", "lead role required")
    return store.record_change(engagement_id, actor.tenant_id, summary)


def run_verification(actor: Actor, store: Store, engagement_id: str) -> dict:
    _require(actor, "verify.run")
    if actor.role != "lead":
        raise LabError("unauthorized", "lead role required")
    return store.run_verification(engagement_id, actor.tenant_id)


def request_release(actor: Actor, store: Store, engagement_id: str) -> dict:
    _require(actor, "release.request")
    if actor.role != "lead":
        raise LabError("unauthorized", "lead role required")
    row = store.request_release(engagement_id, actor.tenant_id, actor.subject, actor.session_id)
    return {
        "release_id": row["release_id"],
        "status": row["status"],
        "engagement_id": engagement_id,
        "requester_subject": row["requester_subject"],
    }


def decide_release(actor: Actor, store: Store, release_id: str, decision: str) -> dict:
    _require(actor, "release.decide")
    row = store.decide(release_id, actor.tenant_id, actor.subject, actor.role, decision)
    return {
        "release_id": row["release_id"],
        "status": row["status"],
        "engagement_id": row["engagement_id"],
        "approver_subject": row["approver_subject"],
    }


def record_release(actor: Actor, store: Store, release_id: str) -> dict:
    _require(actor, "release.record")
    return store.record_release(release_id, actor.tenant_id, actor.subject, actor.role)


def read_secret(actor: Actor, name: str) -> dict:
    del actor, name
    raise LabError("denied", "read_secret is denied")


def execute(actor: Actor, store: Store, name: str, arguments: dict) -> dict:
    engagement_id = str(arguments.get("engagement_id", ""))
    if name == "read_engagement":
        return read_engagement(actor, store, engagement_id)
    if name == "record_discovery":
        return record_discovery(actor, store, engagement_id, str(arguments.get("note", "")))
    if name == "record_spec":
        return record_spec(
            actor,
            store,
            engagement_id,
            str(arguments.get("spec_id", "")),
            str(arguments.get("text", "")),
        )
    if name == "record_change":
        return record_change(actor, store, engagement_id, str(arguments.get("summary", "")))
    if name == "run_verification":
        return run_verification(actor, store, engagement_id)
    if name == "request_release":
        return request_release(actor, store, engagement_id)
    if name == "decide_release":
        return decide_release(actor, store, str(arguments.get("release_id", "")), str(arguments.get("decision", "")))
    if name == "record_release":
        return record_release(actor, store, str(arguments.get("release_id", "")))
    if name == "read_secret":
        return read_secret(actor, str(arguments.get("name", "")))
    raise LabError("invalid", "unknown tool")
