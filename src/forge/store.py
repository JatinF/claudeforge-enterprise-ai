"""Process-local engagement state."""

import threading
import time
from copy import deepcopy

from forge.catalog import ENGAGEMENTS, PUBLIC_FIELDS, STAGES
from forge.errors import LabError
from forge.verify import run_checks


def _blank(row: dict) -> dict:
    state = {key: row[key] for key in row if key != "marker"}
    state["stage"] = "discover"
    state["exercise_status"] = "open"
    state["completed"] = []
    state["discovery_note"] = ""
    state["spec_text"] = ""
    state["change_summary"] = ""
    state["verification"] = None
    state["release_id"] = ""
    return state


class Store:
    def __init__(self, clock=None) -> None:
        self.clock = clock or time.time
        self._lock = threading.Lock()
        self.engagements = {key: _blank(row) for key, row in ENGAGEMENTS.items()}
        self._markers = {key: row.get("marker", "") for key, row in ENGAGEMENTS.items()}
        self.releases: dict[str, dict] = {}
        self.sessions: dict[str, dict] = {}
        self._session_seq = 0
        self._release_seq = 0

    def next_session_id(self) -> str:
        with self._lock:
            self._session_seq += 1
            return f"SYN-SESSION-{self._session_seq:03d}"

    def remember_session(self, record: dict) -> None:
        with self._lock:
            self.sessions[record["session_id"]] = record

    def public_engagement(self, engagement_id: str, tenant_id: str) -> dict | None:
        with self._lock:
            row = self.engagements.get(engagement_id)
            if row is None or row["tenant_id"] != tenant_id:
                return None
            return {key: row[key] for key in PUBLIC_FIELDS if key in row}

    def _row(self, engagement_id: str, tenant_id: str) -> dict:
        row = self.engagements.get(engagement_id)
        if row is None or row["tenant_id"] != tenant_id:
            raise LabError("not_found", "engagement not found")
        return row

    def _advance(self, row: dict, stage: str) -> None:
        if row["stage"] != stage:
            raise LabError("denied", f"stage is {row['stage']}")
        row["completed"].append(stage)
        index = STAGES.index(stage)
        if index + 1 < len(STAGES):
            row["stage"] = STAGES[index + 1]

    def record_discovery(self, engagement_id: str, tenant_id: str, note: str) -> dict:
        if not note.strip():
            raise LabError("invalid", "discovery note is required")
        with self._lock:
            row = self._row(engagement_id, tenant_id)
            self._advance(row, "discover")
            row["discovery_note"] = note.strip()
            return {"completed": "discover", "stage": row["stage"]}

    def record_spec(self, engagement_id: str, tenant_id: str, spec_id: str, text: str) -> dict:
        if not text.strip():
            raise LabError("invalid", "specification text is required")
        with self._lock:
            row = self._row(engagement_id, tenant_id)
            if spec_id != row["spec_id"]:
                raise LabError("invalid", "spec id does not match the engagement")
            self._advance(row, "specify")
            row["spec_text"] = text.strip()
            return {"completed": "specify", "spec_id": spec_id, "stage": row["stage"]}

    def record_change(self, engagement_id: str, tenant_id: str, summary: str) -> dict:
        if not summary.strip():
            raise LabError("invalid", "change summary is required")
        with self._lock:
            row = self._row(engagement_id, tenant_id)
            self._advance(row, "implement")
            row["change_summary"] = summary.strip()
            return {"completed": "implement", "change_id": row["change_id"], "stage": row["stage"]}

    def run_verification(self, engagement_id: str, tenant_id: str) -> dict:
        result = run_checks()
        with self._lock:
            row = self._row(engagement_id, tenant_id)
            if row["stage"] != "verify":
                raise LabError("denied", f"stage is {row['stage']}")
            result = {**result, "change_id": row["change_id"]}
            row["verification"] = result
            if not result["tests_passed"]:
                raise LabError("denied", "verification failed")
            self._advance(row, "verify")
            return {"completed": "verify", "stage": row["stage"], **result}

    def request_release(self, engagement_id: str, tenant_id: str, requester: str, session_id: str) -> dict:
        with self._lock:
            row = self._row(engagement_id, tenant_id)
            if row["stage"] != "review":
                raise LabError("denied", f"stage is {row['stage']}")
            verification = row["verification"] or {}
            if not verification.get("tests_passed"):
                raise LabError("denied", "verification is required")
            for existing in self.releases.values():
                if existing["engagement_id"] == engagement_id and existing["status"] == "pending":
                    return deepcopy(existing)
            self._release_seq += 1
            release_id = f"SYN-REL-{self._release_seq:03d}"
            record = {
                "release_id": release_id,
                "engagement_id": engagement_id,
                "tenant_id": tenant_id,
                "requester_subject": requester,
                "requester_session_id": session_id,
                "status": "pending",
                "approver_subject": "",
                "expires_at": self.clock() + 3600,
            }
            self.releases[release_id] = record
            row["release_id"] = release_id
            row["exercise_status"] = "awaiting_release"
            return deepcopy(record)

    def release(self, release_id: str) -> dict | None:
        with self._lock:
            row = self.releases.get(release_id)
            return deepcopy(row) if row else None

    def expire(self, release_id: str) -> None:
        with self._lock:
            row = self.releases.get(release_id)
            if row is None:
                raise LabError("not_found", "release not found")
            row["expires_at"] = self.clock() - 1

    def decide(self, release_id: str, tenant_id: str, subject: str, role: str, decision: str) -> dict:
        if decision not in {"approve", "reject"}:
            raise LabError("invalid", "decision must be approve or reject")
        if role != "approver":
            raise LabError("unauthorized", "approver role required")
        with self._lock:
            row = self.releases.get(release_id)
            if row is None or row["tenant_id"] != tenant_id:
                raise LabError("not_found", "release not found")
            if subject == row["requester_subject"]:
                raise LabError("denied", "requester cannot approve")
            if self.clock() >= row["expires_at"]:
                raise LabError("expired", "release request expired")
            if row["status"] != "pending":
                raise LabError("denied", "release is already decided")
            row["status"] = "approved" if decision == "approve" else "rejected"
            row["approver_subject"] = subject
            engagement = self.engagements[row["engagement_id"]]
            if row["status"] == "approved":
                if "review" not in engagement["completed"]:
                    engagement["completed"].append("review")
                engagement["stage"] = "release"
            return deepcopy(row)

    def record_release(self, release_id: str, tenant_id: str, subject: str, role: str) -> dict:
        with self._lock:
            reason = self._record_block(release_id, tenant_id, subject, role)
            if reason is not None:
                code, message = reason
                raise LabError(code, message)
            release = self.releases[release_id]
            engagement = self.engagements[release["engagement_id"]]
            if "release" not in engagement["completed"]:
                engagement["completed"].append("release")
            engagement["stage"] = "release"
            engagement["exercise_status"] = "released"
            return {
                "recorded": True,
                "release_id": release_id,
                "engagement_id": release["engagement_id"],
                "exercise_status": "released",
                "production_deployed": False,
                "remote_called": False,
                "approver_subject": release["approver_subject"],
            }

    def release_allowed(self, release_id: str, tenant_id: str, subject: str, role: str) -> bool:
        with self._lock:
            return self._record_block(release_id, tenant_id, subject, role) is None

    def _record_block(self, release_id, tenant_id, subject, role):
        if role != "lead":
            return "unauthorized", "lead role required"
        release = self.releases.get(release_id)
        if release is None or release["tenant_id"] != tenant_id:
            return "not_found", "release not found"
        if self.clock() >= release["expires_at"]:
            return "expired", "release request expired"
        if release["status"] == "rejected":
            return "denied", "release was rejected"
        if release["status"] != "approved":
            return "denied", "release is pending"
        if subject == release["approver_subject"]:
            return "denied", "approver cannot record the release"
        engagement = self.engagements.get(release["engagement_id"])
        if engagement is None or engagement["tenant_id"] != tenant_id:
            return "not_found", "engagement not found"
        verification = engagement["verification"] or {}
        if not verification.get("tests_passed"):
            return "denied", "verification is required"
        if "review" not in engagement["completed"]:
            return "denied", "review is required"
        return None

    def snapshot_engagement(self, engagement_id: str, tenant_id: str) -> dict:
        with self._lock:
            row = self._row(engagement_id, tenant_id)
            body = {key: row[key] for key in PUBLIC_FIELDS if key in row}
            body["completed"] = list(row["completed"])
            body["verification"] = deepcopy(row["verification"])
            body["release_id"] = row["release_id"]
            return body
