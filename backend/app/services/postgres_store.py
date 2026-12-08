from asyncio import to_thread
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock
from uuid import UUID, uuid4

import psycopg
from psycopg.types.json import Jsonb

from app.core.errors import AgentError
from app.schemas.job import SearchQuery
from app.schemas.matching import SearchReport
from app.schemas.resume import ResumeProfile
from app.services.storage import StoredResume, merge_queries


def decode_queries(value: list | dict) -> tuple[list[SearchQuery], list[SearchQuery]]:
    """Existing rows stored a list containing history and cannot identify the active queries."""
    history = value.get("history", []) if isinstance(value, dict) else value
    active = value.get("active", []) if isinstance(value, dict) else []
    return ([SearchQuery.model_validate(query) for query in history],
            [SearchQuery.model_validate(query) for query in active])


class PostgresStore:
    """Persist parsed resumes, unique queries, and completed search reports."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._initialized = False
        self._schema_lock = Lock()

    @contextmanager
    def _connection(self) -> Iterator[psycopg.Connection]:
        try:
            with psycopg.connect(self._dsn, connect_timeout=5, prepare_threshold=None) as connection:
                if not self._initialized:
                    self._initialize(connection)
                with connection.transaction():
                    connection.execute("SET LOCAL statement_timeout = '10s'")
                    yield connection
        except psycopg.Error as exc:
            raise AgentError("PostgreSQL storage is unavailable. Check the database configuration.", 503) from exc

    def _initialize(self, connection: psycopg.Connection) -> None:
        with self._schema_lock:
            if self._initialized:
                return
            with connection.transaction():
                connection.execute("SELECT pg_advisory_xact_lock(92510145)")
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS rolepilot_resumes (
                        id uuid PRIMARY KEY,
                        profile jsonb NOT NULL,
                        filename text NOT NULL,
                        queries jsonb NOT NULL DEFAULT '[]'::jsonb,
                        updated_at timestamptz NOT NULL DEFAULT now()
                    )
                """)
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS rolepilot_search_reports (
                        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                        resume_id uuid REFERENCES rolepilot_resumes(id),
                        report jsonb NOT NULL,
                        created_at timestamptz NOT NULL DEFAULT now()
                    )
                """)
                connection.execute("""
                    CREATE INDEX IF NOT EXISTS rolepilot_reports_by_resume
                    ON rolepilot_search_reports (resume_id, id DESC)
                """)
            self._initialized = True

    async def save_resume(
        self, profile: ResumeProfile, filename: str, queries: list[SearchQuery],
        resume_id: UUID | None = None, report: SearchReport | None = None,
    ) -> StoredResume:
        return await to_thread(self._save_resume, profile, filename, queries, resume_id or uuid4(), report)

    def _save_resume(
        self, profile: ResumeProfile, filename: str, queries: list[SearchQuery],
        resume_id: UUID, report: SearchReport | None,
    ) -> StoredResume:
        with self._connection() as connection:
            result = connection.execute("""
                INSERT INTO rolepilot_resumes (id, profile, filename) VALUES (%s, %s, %s)
                ON CONFLICT (id) DO UPDATE
                    SET profile = EXCLUDED.profile, filename = EXCLUDED.filename, updated_at = now()
                RETURNING queries
            """, (resume_id, Jsonb(profile.model_dump(mode="json")), filename)).fetchone()
            previous, _ = decode_queries(result[0])
            active = merge_queries(queries, [])
            merged = merge_queries(active, previous)
            packed = {key: [query.model_dump(mode="json") for query in batch]
                      for key, batch in (("history", merged), ("active", active))}
            connection.execute("UPDATE rolepilot_resumes SET queries = %s WHERE id = %s", (Jsonb(packed), resume_id))
            if report is not None:
                self._insert_search(connection, report, resume_id)
        return StoredResume(resume_id, profile, filename, merged, active)

    async def get_resume(self, resume_id: UUID) -> StoredResume:
        return await to_thread(self._get_resume, resume_id)

    def _get_resume(self, resume_id: UUID) -> StoredResume:
        with self._connection() as connection:
            row = connection.execute("SELECT profile, filename, queries FROM rolepilot_resumes WHERE id = %s",
                                     (resume_id,)).fetchone()
        if row is None:
            raise AgentError("Resume identifier was not found.", 404)
        history, active = decode_queries(row[2])
        return StoredResume(resume_id, ResumeProfile.model_validate(row[0]), row[1], history, active)

    @staticmethod
    def _insert_search(connection: psycopg.Connection, report: SearchReport, resume_id: UUID | None) -> None:
        connection.execute("INSERT INTO rolepilot_search_reports (resume_id, report) VALUES (%s, %s)",
                           (resume_id, Jsonb(report.model_dump(mode="json"))))

    async def save_search(self, report: SearchReport, resume_id: UUID | None = None) -> None:
        await to_thread(self._save_search, report, resume_id)

    def _save_search(self, report: SearchReport, resume_id: UUID | None) -> None:
        with self._connection() as connection:
            self._insert_search(connection, report, resume_id)

    async def latest_search(self, resume_id: UUID | None = None) -> SearchReport | None:
        return await to_thread(self._latest_search, resume_id)

    def _latest_search(self, resume_id: UUID | None) -> SearchReport | None:
        with self._connection() as connection:
            if resume_id is None:
                row = connection.execute("SELECT report FROM rolepilot_search_reports ORDER BY id DESC LIMIT 1").fetchone()
            else:
                row = connection.execute("""
                    SELECT report FROM rolepilot_search_reports WHERE resume_id = %s ORDER BY id DESC LIMIT 1
                """, (resume_id,)).fetchone()
        return SearchReport.model_validate(row[0]) if row else None
