"""GPU Runner health/dispatch client and bounded async background science job runner."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

_ORIG_URLOPEN = urllib.request.urlopen


def _http_json(
    url: str,
    method: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout_s: float = 3.0,
) -> Dict[str, Any]:
    data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data_bytes is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url=url, data=data_bytes, headers=headers, method=method.upper())
    if urllib.request.urlopen is not _ORIG_URLOPEN:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout_s) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


class GpuRunnerClient:
    """Client for optional remote SDL_GPU_RUNNER_URL with honest local CPU fallback."""

    def __init__(self, runner_url: Optional[str] = None, timeout_s: float = 3.0) -> None:
        raw = runner_url if runner_url is not None else os.environ.get("SDL_GPU_RUNNER_URL", "")
        self.runner_url: Optional[str] = str(raw).strip().rstrip("/") or None
        self.timeout_s: float = max(0.5, min(15.0, float(timeout_s)))

    def health(self) -> Dict[str, Any]:
        if not self.runner_url:
            return {
                "configured": False,
                "healthy": False,
                "mode": "local_cpu_spec_runner",
                "runner_url": None,
                "disclosure": "SDL_GPU_RUNNER_URL unset; compute jobs run in local CPU spec runner.",
            }
        try:
            upstream = _http_json(f"{self.runner_url}/health", "GET", timeout_s=self.timeout_s)
            healthy = str(upstream.get("status", "ok")).lower() in ("ok", "healthy", "ready")
            return {
                "configured": True,
                "healthy": healthy,
                "mode": "remote_gpu_runner" if healthy else "local_cpu_spec_runner",
                "runner_url": self.runner_url,
                "upstream": upstream,
                "disclosure": (
                    f"Remote GPU runner healthy at {self.runner_url}."
                    if healthy
                    else f"Remote GPU runner degraded at {self.runner_url}; falling back to local CPU spec runner."
                ),
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "configured": True,
                "healthy": False,
                "mode": "local_cpu_spec_runner",
                "runner_url": self.runner_url,
                "error": str(exc),
                "disclosure": (
                    f"Remote GPU runner unreachable at {self.runner_url}; "
                    "falling back to local CPU spec runner."
                ),
            }

    def dispatch(
        self,
        engine: str,
        params: Dict[str, Any],
        *,
        require_remote: bool = False,
    ) -> Dict[str, Any]:
        clean_engine = str(engine or "boltz-2").strip()
        clean_params = dict(params or {})
        if not self.runner_url:
            if require_remote:
                raise RuntimeError("SDL_GPU_RUNNER_URL is unset and require_remote=True")
            return {
                "remote_dispatched": False,
                "runtime_mode": "local_cpu_spec_runner",
                "engine": clean_engine,
                "runner_url": None,
                "fallback_reason": "SDL_GPU_RUNNER_URL unset",
                "disclosure": "Executed in local CPU spec runner (SDL_GPU_RUNNER_URL unset).",
            }

        try:
            remote_res = _http_json(
                f"{self.runner_url}/dispatch",
                "POST",
                payload={"engine": clean_engine, "params": clean_params},
                timeout_s=self.timeout_s,
            )
            return {
                "remote_dispatched": True,
                "runtime_mode": "remote_gpu_runner",
                "engine": clean_engine,
                "runner_url": self.runner_url,
                "remote_result": remote_res,
                "disclosure": f"Dispatched {clean_engine} to remote GPU runner at {self.runner_url}.",
            }
        except Exception as exc:  # noqa: BLE001
            if require_remote:
                raise RuntimeError(
                    f"Remote GPU runner dispatch failed for {clean_engine} ({self.runner_url}): {exc}"
                ) from exc
            return {
                "remote_dispatched": False,
                "runtime_mode": "local_cpu_spec_runner",
                "engine": clean_engine,
                "runner_url": self.runner_url,
                "fallback_reason": str(exc),
                "disclosure": (
                    f"Remote GPU runner unreachable ({exc}); fell back to local CPU spec runner."
                ),
            }


class AsyncScienceJobRunner:
    """Bounded ThreadPoolExecutor async background job runner with tenant-isolated persistence."""

    def __init__(
        self,
        db_path: str | Path = ":memory:",
        *,
        max_workers: int = 4,
        database_url: Optional[str] = None,
        pg_store: Optional[Any] = None,
    ) -> None:
        self._lock = threading.Lock()
        self._closed = False
        self._events: Dict[str, threading.Event] = {}
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, min(16, int(max_workers))),
            thread_name_prefix="sf-sci-job",
        )

        self._pg_store = pg_store
        if self._pg_store is None:
            try:
                from packages.kernel.pg_store import create_job_store

                self._pg_store = create_job_store(database_url=database_url)
            except Exception:  # noqa: BLE001
                self._pg_store = None

        self._conn: Optional[sqlite3.Connection] = None
        if self._pg_store is None:
            resolved = str(db_path or ":memory:").strip() or ":memory:"
            if resolved != ":memory:":
                Path(resolved).parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(resolved, check_same_thread=False, timeout=10.0)
            self._conn.row_factory = sqlite3.Row
            self._init_sqlite_schema()

    def _init_sqlite_schema(self) -> None:
        assert self._conn is not None
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS async_jobs (
                    job_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    job_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    idempotency_key TEXT,
                    payload_json TEXT NOT NULL,
                    result_json TEXT,
                    error_text TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_async_jobs_tenant ON async_jobs (tenant_id, created_at DESC)"
            )
            self._conn.commit()

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "job_id": str(row["job_id"]),
            "tenant_id": str(row["tenant_id"]),
            "domain": str(row["domain"]),
            "job_type": str(row["job_type"]),
            "status": str(row["status"]),
            "idempotency_key": row["idempotency_key"],
            "payload": json.loads(row["payload_json"] or "{}"),
            "result": json.loads(row["result_json"]) if row["result_json"] is not None else None,
            "error": row["error_text"],
            "created_at": float(row["created_at"]),
            "updated_at": float(row["updated_at"]),
        }

    def _save_job(self, job: Dict[str, Any]) -> None:
        if self._pg_store is not None:
            self._pg_store.save_job(job)
            return
        with self._lock:
            if self._closed or self._conn is None:
                return
            payload_json = json.dumps(job.get("payload") or {}, separators=(",", ":"), sort_keys=True, default=str)
            result_val = job.get("result")
            result_json = (
                json.dumps(result_val, separators=(",", ":"), sort_keys=True, default=str)
                if result_val is not None
                else None
            )
            self._conn.execute(
                """
                INSERT INTO async_jobs
                    (job_id, tenant_id, domain, job_type, status, idempotency_key,
                     payload_json, result_json, error_text, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status = excluded.status,
                    result_json = excluded.result_json,
                    error_text = excluded.error_text,
                    updated_at = excluded.updated_at
                """,
                (
                    job["job_id"],
                    job["tenant_id"],
                    job["domain"],
                    job["job_type"],
                    job["status"],
                    job.get("idempotency_key"),
                    payload_json,
                    result_json,
                    job.get("error"),
                    float(job["created_at"]),
                    float(job["updated_at"]),
                ),
            )
            self._conn.commit()

    def _find_idempotent(
        self,
        tenant_id: str,
        job_type: str,
        idempotency_key: str,
    ) -> Optional[Dict[str, Any]]:
        if self._pg_store is not None:
            return self._pg_store.find_by_idempotency_key(tenant_id, job_type, idempotency_key)
        with self._lock:
            if self._closed or self._conn is None:
                return None
            row = self._conn.execute(
                """
                SELECT * FROM async_jobs
                WHERE tenant_id = ? AND job_type = ? AND idempotency_key = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (tenant_id, job_type, idempotency_key),
            ).fetchone()
            return self._row_to_job(row) if row else None

    def submit(
        self,
        tenant_id: str,
        job_type: str,
        fn: Callable[[], Any],
        *,
        domain: str = "science",
        idempotency_key: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        clean_tenant = str(tenant_id or "").strip()
        if not clean_tenant:
            raise ValueError("tenant_id must be non-empty")
        clean_type = str(job_type or "science_task").strip() or "science_task"
        clean_domain = str(domain or "science").strip() or "science"
        clean_idem = str(idempotency_key).strip() if idempotency_key else None
        if self._closed:
            raise RuntimeError("AsyncScienceJobRunner is closed")

        if clean_idem:
            existing = self._find_idempotent(clean_tenant, clean_type, clean_idem)
            if existing is not None:
                return existing

        now = round(time.time(), 6)
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        job_record: Dict[str, Any] = {
            "job_id": job_id,
            "tenant_id": clean_tenant,
            "domain": clean_domain,
            "job_type": clean_type,
            "status": "queued",
            "idempotency_key": clean_idem,
            "payload": dict(payload or {}),
            "result": None,
            "error": None,
            "created_at": now,
            "updated_at": now,
        }
        ev = threading.Event()
        with self._lock:
            self._events[job_id] = ev
        self._save_job(job_record)

        def _run_job() -> None:
            try:
                running_rec = {**job_record, "status": "running", "updated_at": round(time.time(), 6)}
                self._save_job(running_rec)
                res = fn()
                done_rec = {
                    **running_rec,
                    "status": "completed",
                    "result": res,
                    "error": None,
                    "updated_at": round(time.time(), 6),
                }
                self._save_job(done_rec)
            except Exception as exc:  # noqa: BLE001
                fail_rec = {
                    **job_record,
                    "status": "failed",
                    "result": None,
                    "error": str(exc),
                    "updated_at": round(time.time(), 6),
                }
                self._save_job(fail_rec)
            finally:
                ev.set()
                with self._lock:
                    self._events.pop(job_id, None)

        self._executor.submit(_run_job)
        return job_record

    def get(self, job_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
        clean_tenant = str(tenant_id or "").strip()
        clean_id = str(job_id or "").strip()
        if not clean_tenant or not clean_id:
            return None
        if self._pg_store is not None:
            return self._pg_store.get_job(clean_id, clean_tenant)
        with self._lock:
            if self._closed or self._conn is None:
                return None
            row = self._conn.execute(
                "SELECT * FROM async_jobs WHERE job_id = ? AND tenant_id = ?",
                (clean_id, clean_tenant),
            ).fetchone()
            return self._row_to_job(row) if row else None

    def list_jobs(self, tenant_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        clean_tenant = str(tenant_id or "").strip()
        if not clean_tenant:
            return []
        capped = max(1, min(200, int(limit)))
        if self._pg_store is not None:
            return self._pg_store.list_jobs(clean_tenant, limit=capped)
        with self._lock:
            if self._closed or self._conn is None:
                return []
            rows = self._conn.execute(
                "SELECT * FROM async_jobs WHERE tenant_id = ? ORDER BY created_at DESC LIMIT ?",
                (clean_tenant, capped),
            ).fetchall()
            return [self._row_to_job(r) for r in rows]

    def wait(self, job_id: str, tenant_id: str, timeout_s: float = 10.0) -> Optional[Dict[str, Any]]:
        rec = self.get(job_id, tenant_id)
        if rec is None:
            return None
        if rec["status"] in ("completed", "failed"):
            return rec
        with self._lock:
            ev = self._events.get(job_id)
        if ev is not None:
            ev.wait(timeout=max(0.05, min(60.0, float(timeout_s))))
        return self.get(job_id, tenant_id)

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            for ev in self._events.values():
                ev.set()
            self._events.clear()
        try:
            self._executor.shutdown(wait=False, cancel_futures=True)
        finally:
            if self._pg_store is not None:
                try:
                    self._pg_store.close()
                except Exception:  # noqa: BLE001
                    pass
            if self._conn is not None:
                with self._lock:
                    try:
                        self._conn.close()
                    finally:
                        self._conn = None
