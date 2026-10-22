"""Fixture bearers. They authorize nothing outside this process."""

from dataclasses import dataclass

from mcp.server.auth.provider import AccessToken

from forge.errors import LabError


@dataclass(frozen=True)
class Actor:
    subject: str
    tenant_id: str
    role: str
    scopes: frozenset[str]
    session_id: str = ""


class LabAccessToken(AccessToken):
    role: str
    tenant_id: str
    subject: str


_TOKEN_ROWS = {
    "dev-lead-harbor": (
        "lead-harbor",
        "SYN-USER-NESSA",
        "tenant-harbor",
        "lead",
        frozenset({"engagement.read", "stage.write", "verify.run", "release.request", "release.record"}),
    ),
    "dev-approver-harbor": (
        "approver-harbor",
        "SYN-USER-ELIAS",
        "tenant-harbor",
        "approver",
        frozenset({"engagement.read", "release.decide"}),
    ),
    "dev-lead-pilot": (
        "lead-pilot",
        "SYN-USER-PRIYA",
        "tenant-pilot",
        "lead",
        frozenset({"engagement.read", "stage.write", "verify.run", "release.request", "release.record"}),
    ),
    "dev-self-harbor": (
        "self-harbor",
        "SYN-USER-NESSA",
        "tenant-harbor",
        "approver",
        frozenset({"engagement.read", "release.decide"}),
    ),
}


def issue(token: str) -> LabAccessToken | None:
    row = _TOKEN_ROWS.get(token)
    if row is None:
        return None
    client_id, subject, tenant_id, role, scopes = row
    return LabAccessToken(
        token=token,
        client_id=client_id,
        scopes=sorted(scopes),
        role=role,
        tenant_id=tenant_id,
        subject=subject,
    )


def actor_from_token(token: str, session_id: str = "") -> Actor:
    issued = issue(token)
    if issued is None:
        raise LabError("unauthorized", "authentication required")
    return Actor(issued.subject, issued.tenant_id, issued.role, frozenset(issued.scopes), session_id)


def actor_from_access(access: LabAccessToken, session_id: str = "") -> Actor:
    return Actor(access.subject, access.tenant_id, access.role, frozenset(access.scopes), session_id)
