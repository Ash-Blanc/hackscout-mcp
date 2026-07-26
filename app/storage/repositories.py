from __future__ import annotations

import json
import sqlite3
import threading
from typing import Any

from app.models.hackathon import Hackathon
from app.models.project import ProjectProfile
from app.models.scores import FitScore
from app.models.submission import PublicSubmission
from app.storage.db import init_db


class Repository:
    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        self.conn = conn or init_db()
        # Serialize access — Agno runs toolkit tools on worker threads.
        self._lock = threading.RLock()

    def upsert_hackathon(self, hackathon: Hackathon) -> Hackathon:
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO hackathons (id, data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    data = excluded.data,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (hackathon.id, hackathon.model_dump_json()),
            )
            self.conn.commit()
        return hackathon

    def get_hackathon(self, hackathon_id: str) -> Hackathon | None:
        with self._lock:
            row = self.conn.execute(
                "SELECT data FROM hackathons WHERE id = ?", (hackathon_id,)
            ).fetchone()
        if not row:
            return None
        return Hackathon.model_validate_json(row["data"])

    def list_hackathons(self) -> list[Hackathon]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT data FROM hackathons ORDER BY updated_at DESC"
            ).fetchall()
        return [Hackathon.model_validate_json(r["data"]) for r in rows]

    def upsert_project(self, project: ProjectProfile) -> ProjectProfile:
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO projects (id, data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    data = excluded.data,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (project.id, project.model_dump_json()),
            )
            self.conn.commit()
        return project

    def get_project(self, project_id: str) -> ProjectProfile | None:
        with self._lock:
            row = self.conn.execute(
                "SELECT data FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        if not row:
            return None
        return ProjectProfile.model_validate_json(row["data"])

    def upsert_submission(self, submission: PublicSubmission) -> PublicSubmission:
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO submissions (id, hackathon_id, data, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    hackathon_id = excluded.hackathon_id,
                    data = excluded.data,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (submission.id, submission.hackathon_id, submission.model_dump_json()),
            )
            self.conn.commit()
        return submission

    def list_submissions(self, hackathon_id: str) -> list[PublicSubmission]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT data FROM submissions WHERE hackathon_id = ?",
                (hackathon_id,),
            ).fetchall()
        return [PublicSubmission.model_validate_json(r["data"]) for r in rows]

    def upsert_fit_score(self, score: FitScore) -> FitScore:
        track_id = score.track_id or ""
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO fit_scores (project_id, hackathon_id, track_id, data, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(project_id, hackathon_id, track_id) DO UPDATE SET
                    data = excluded.data,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (score.project_id, score.hackathon_id, track_id, score.model_dump_json()),
            )
            self.conn.commit()
        return score

    def watch_hackathon(
        self, hackathon_id: str, snapshot: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO watches (hackathon_id, created_at, last_refreshed_at, snapshot_json)
                VALUES (?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, ?)
                ON CONFLICT(hackathon_id) DO UPDATE SET
                    last_refreshed_at = CURRENT_TIMESTAMP,
                    snapshot_json = COALESCE(excluded.snapshot_json, watches.snapshot_json)
                """,
                (hackathon_id, json.dumps(snapshot) if snapshot is not None else None),
            )
            self.conn.commit()
        return self.get_watch(hackathon_id) or {"hackathon_id": hackathon_id}

    def get_watch(self, hackathon_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.conn.execute(
                "SELECT * FROM watches WHERE hackathon_id = ?", (hackathon_id,)
            ).fetchone()
        if not row:
            return None
        return {
            "hackathon_id": row["hackathon_id"],
            "created_at": row["created_at"],
            "last_refreshed_at": row["last_refreshed_at"],
            "snapshot": json.loads(row["snapshot_json"]) if row["snapshot_json"] else None,
        }

    def list_watches(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self.conn.execute("SELECT hackathon_id FROM watches").fetchall()
            ids = [r["hackathon_id"] for r in rows]
        out: list[dict[str, Any]] = []
        for hid in ids:
            w = self.get_watch(hid)
            if w:
                out.append(w)
        return out

    def update_watch_snapshot(
        self, hackathon_id: str, snapshot: dict[str, Any]
    ) -> dict[str, Any]:
        with self._lock:
            self.conn.execute(
                """
                UPDATE watches
                SET snapshot_json = ?, last_refreshed_at = CURRENT_TIMESTAMP
                WHERE hackathon_id = ?
                """,
                (json.dumps(snapshot), hackathon_id),
            )
            self.conn.commit()
        return self.get_watch(hackathon_id) or {"hackathon_id": hackathon_id}

    def save_scout_run(self, run: dict[str, Any]) -> dict[str, Any]:
        run_id = run.get("run_id")
        if not run_id:
            raise ValueError("scout run missing run_id")
        agent_id = (run.get("agent") or {}).get("id") or "unknown"
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO scout_runs (id, agent_id, data, created_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    agent_id = excluded.agent_id,
                    data = excluded.data
                """,
                (run_id, agent_id, json.dumps(run)),
            )
            self.conn.commit()
        return run

    def get_scout_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.conn.execute(
                "SELECT data FROM scout_runs WHERE id = ?", (run_id,)
            ).fetchone()
        if not row:
            return None
        return json.loads(row["data"])
