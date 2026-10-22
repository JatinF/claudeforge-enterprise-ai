"""Local delivery sessions. A session is not a Claude Code session."""

from dataclasses import dataclass, field

from forge.auth import Actor
from forge.permissions import (
    CHILD_ALLOWED,
    CHILD_DENIED,
    CHILD_MODE,
    LEAD_ALLOWED,
    LEAD_ASK,
    LEAD_DENIED,
    set_permission_mode,
)


@dataclass
class Session:
    session_id: str
    tenant_id: str
    subject: str
    role: str
    scopes: frozenset[str]
    engagement_id: str
    mode: str = "default"
    allowed_tools: list[str] = field(default_factory=lambda: list(LEAD_ALLOWED))
    disallowed_tools: list[str] = field(default_factory=lambda: list(LEAD_DENIED))
    ask_rules: list[str] = field(default_factory=lambda: list(LEAD_ASK))
    parent_id: str | None = None
    can_widen: bool = True
    context: dict = field(default_factory=dict)
    messages: list = field(default_factory=list)
    audit: list = field(default_factory=list)
    release_id: str = ""
    status: str = "OPEN"
    completion_claimed: bool = False
    production_deployed: bool = False
    model_text: str = ""

    def actor(self) -> Actor:
        return Actor(self.subject, self.tenant_id, self.role, self.scopes, self.session_id)

    def set_mode(self, mode: str) -> str:
        return set_permission_mode(self, mode)

    def snapshot(self) -> dict:
        return {
            "session_id": self.session_id,
            "parent_id": self.parent_id,
            "tenant_id": self.tenant_id,
            "subject": self.subject,
            "role": self.role,
            "mode": self.mode,
            "engagement_id": self.engagement_id,
            "release_id": self.release_id,
            "status": self.status,
            "completion_claimed": self.completion_claimed,
            "production_deployed": self.production_deployed,
            "can_widen": self.can_widen,
            "context": dict(self.context),
        }


def lead_session(store, actor: Actor, engagement_id: str) -> Session:
    session = Session(
        session_id=store.next_session_id(),
        tenant_id=actor.tenant_id,
        subject=actor.subject,
        role="lead",
        scopes=actor.scopes,
        engagement_id=engagement_id,
        context={
            "tenant_id": actor.tenant_id,
            "engagement_id": engagement_id,
            "task": "move SYN-CHANGE-001 through the governed stages",
        },
    )
    store.remember_session(session.snapshot())
    return session


def child_session(store, parent: Session, task: str) -> Session:
    """Copy tenant and engagement context. The child cannot release or widen."""
    session = Session(
        session_id=store.next_session_id(),
        tenant_id=parent.tenant_id,
        subject=parent.subject,
        role="lead",
        scopes=frozenset({"engagement.read", "stage.write"}),
        engagement_id=parent.engagement_id,
        mode=CHILD_MODE,
        allowed_tools=list(CHILD_ALLOWED),
        disallowed_tools=list(CHILD_DENIED),
        ask_rules=[],
        parent_id=parent.session_id,
        can_widen=False,
        context={
            "tenant_id": parent.tenant_id,
            "engagement_id": parent.engagement_id,
            "task": task,
            "parent_id": parent.session_id,
        },
    )
    store.remember_session(session.snapshot())
    return session
