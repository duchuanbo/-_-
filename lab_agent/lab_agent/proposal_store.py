from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    session_id: str
    operator_id: str
    task: dict[str, Any]
    state_snapshot: dict[str, Any]
    plan_hash: str
    approval_nonce: str
    status: str
    created_at: float
    expires_at: float


@dataclass(frozen=True)
class CommitVerification:
    ok: bool
    reason: str = ""


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256_prefixed(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


class ProposalStore:
    def __init__(self, db_path: str | Path):
        self._db_path = Path(db_path)
        self._init_db()

    def _init_db(self):
        with closing(self._connect()) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS proposals (
                    proposal_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    operator_id TEXT NOT NULL,
                    task_json TEXT NOT NULL,
                    state_snapshot_json TEXT DEFAULT '{}',
                    plan_hash TEXT NOT NULL,
                    approval_nonce_hash TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.commit()

    def _connect(self):
        return sqlite3.connect(str(self._db_path))

    def create_task_proposal(self, session_id: str, operator_id: str, task: dict[str, Any],
                             state_snapshot: dict[str, Any], ttl_s: float, now: float | None = None) -> Proposal:
        created_at = time.time() if now is None else now
        expires_at = created_at + ttl_s
        task_json = _canonical_json(task)
        plan_hash = _sha256_prefixed(task_json)
        approval_nonce = secrets.token_urlsafe(24)
        approval_nonce_hash = _sha256_prefixed(approval_nonce)

        with closing(self._connect()) as conn:
            for _ in range(10):
                proposal_id = "prop_" + secrets.token_urlsafe(16)
                try:
                    conn.execute(
                        """INSERT INTO proposals VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
                        (proposal_id, session_id, operator_id, task_json,
                         _canonical_json(state_snapshot), plan_hash, approval_nonce_hash,
                         created_at, expires_at, created_at),
                    )
                    break
                except sqlite3.IntegrityError:
                    continue
            else:
                raise RuntimeError("failed to allocate unique proposal_id")
            conn.commit()

        return Proposal(proposal_id=proposal_id, session_id=session_id, operator_id=operator_id,
                        task=dict(task), state_snapshot=dict(state_snapshot),
                        plan_hash=plan_hash, approval_nonce=approval_nonce,
                        status="pending", created_at=created_at, expires_at=expires_at)

    def approve(self, proposal_id: str, plan_hash: str, approval_nonce: str) -> dict[str, Any]:
        row = self._get_row(proposal_id)
        if row is None:
            return {"ok": False, "reason": "proposal_not_found"}
        if row["status"] != "pending":
            return {"ok": False, "reason": "proposal_not_pending"}
        if plan_hash != row["plan_hash"]:
            return {"ok": False, "reason": "plan_hash_mismatch"}
        if _sha256_prefixed(approval_nonce) != row["approval_nonce_hash"]:
            return {"ok": False, "reason": "approval_nonce_mismatch"}
        if time.time() > row["expires_at"]:
            return {"ok": False, "reason": "proposal_expired"}
        return {"ok": True, "task": json.loads(row["task_json"]),
                "proposal_id": proposal_id, "plan_hash": plan_hash}

    def mark_committed(self, proposal_id: str) -> bool:
        with closing(self._connect()) as conn:
            cursor = conn.execute(
                "UPDATE proposals SET status='committed', updated_at=? WHERE proposal_id=? AND status='pending'",
                (time.time(), proposal_id),
            )
            conn.commit()
            return cursor.rowcount == 1

    def reject(self, proposal_id: str) -> bool:
        with closing(self._connect()) as conn:
            cursor = conn.execute(
                "UPDATE proposals SET status='rejected', updated_at=? WHERE proposal_id=? AND status='pending'",
                (time.time(), proposal_id),
            )
            conn.commit()
            return cursor.rowcount == 1

    def list_pending(self, session_id: str) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM proposals WHERE session_id=? AND status='pending' AND expires_at>=? ORDER BY created_at ASC",
                (session_id, time.time()),
            ).fetchall()
        return [{"proposal_id": r["proposal_id"], "task": json.loads(r["task_json"]),
                 "plan_hash": r["plan_hash"], "status": r["status"],
                 "created_at": r["created_at"], "expires_at": r["expires_at"]} for r in rows]

    def _get_row(self, proposal_id: str) -> dict | None:
        with closing(self._connect()) as conn:
            conn.row_factory = None
            row = conn.execute("SELECT * FROM proposals WHERE proposal_id=?", (proposal_id,)).fetchone()
        if row is None:
            return None
        cols = ["proposal_id", "session_id", "operator_id", "task_json", "state_snapshot_json",
                "plan_hash", "approval_nonce_hash", "status", "created_at", "expires_at", "updated_at",
                "committed_task_id", "rejection_reason"]
        return dict(zip(cols, row))
