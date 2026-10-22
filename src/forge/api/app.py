"""Local HTTP kit. Bearer tokens are fixtures."""

from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from forge import __version__
from forge.auth import Actor, actor_from_token
from forge.delivery import build_pack
from forge.errors import LabError
from forge.gates import DEPLOYMENT_DECISION, GATES
from forge.session import Session
from forge.store import Store
from forge.workflow import decide, public_view, resume, start

_STATUS = {
    "not_found": 404,
    "unauthorized": 403,
    "denied": 403,
    "expired": 409,
    "invalid": 400,
}


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve", "reject"]


def create_app() -> FastAPI:
    app = FastAPI(title="ClaudeForge delivery kit", version=__version__)
    app.state.store = Store()
    app.state.sessions = {}

    @app.exception_handler(LabError)
    def _on_lab_error(_request, exc: LabError):
        return JSONResponse(status_code=_STATUS.get(exc.code, 400), content={"error": exc.code, "detail": exc.message})

    def require_actor(authorization: str | None = Header(default=None)) -> Actor:
        if authorization is None or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="authentication required")
        token = authorization.split(" ", 1)[1].strip()
        try:
            return actor_from_token(token)
        except LabError:
            raise HTTPException(status_code=401, detail="authentication required") from None

    def owned(session_id: str, actor: Actor) -> Session:
        session = app.state.sessions.get(session_id)
        if session is None or session.tenant_id != actor.tenant_id:
            raise LabError("not_found", "engagement not found")
        return session

    @app.get("/healthz")
    def healthz():
        return {
            "status": "ok",
            "package": "claudeforge-enterprise-ai",
            "version": __version__,
            "mode": "local-mock",
            "remote_called": False,
            "real_customer": 0,
            "deployment_decision": DEPLOYMENT_DECISION,
            "gates": GATES,
        }

    @app.post("/v1/engagements/{engagement_id}/start")
    def open_engagement(engagement_id: str, actor: Actor = Depends(require_actor)):
        session, report = start(app.state.store, actor, engagement_id)
        app.state.sessions[session.session_id] = session
        return public_view(session, app.state.store, report)

    @app.get("/v1/engagements/{session_id}")
    def get_engagement(session_id: str, actor: Actor = Depends(require_actor)):
        return public_view(owned(session_id, actor), app.state.store)

    @app.post("/v1/releases/{release_id}/decision")
    def post_decision(release_id: str, body: DecisionIn, actor: Actor = Depends(require_actor)):
        return decide(app.state.store, actor, release_id, body.decision)

    @app.post("/v1/engagements/{session_id}/resume")
    def post_resume(session_id: str, actor: Actor = Depends(require_actor)):
        session = owned(session_id, actor)
        if session.subject != actor.subject:
            raise LabError("unauthorized", "only the requesting lead can resume")
        session, report = resume(app.state.store, session)
        return public_view(session, app.state.store, report)

    @app.get("/v1/engagements/{session_id}/pack")
    def get_pack(session_id: str, actor: Actor = Depends(require_actor)):
        return build_pack(owned(session_id, actor), app.state.store)

    @app.get("/v1/audit/{session_id}")
    def get_audit(session_id: str, actor: Actor = Depends(require_actor)):
        session = owned(session_id, actor)
        return {"session_id": session.session_id, "audit": session.audit}

    return app
