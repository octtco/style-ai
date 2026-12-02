from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import shutil
import threading
import time
from typing import Any, Callable, Iterator, Optional
import uuid

from fastapi import HTTPException

JOB_ID_RE = re.compile(r"^[a-f0-9]{32}$")
PRIVATE_ASSET_WHITELIST = frozenset({"original.jpg", "daily.png", "advance.png", "breakthrough.png"})
PLAN_TERMINAL_STATUSES = frozenset({"ready", "failed", "skipped", "cancelled"})


def validate_job_id(job_id: str) -> str:
    cleaned = (job_id or "").strip().lower()
    if not JOB_ID_RE.match(cleaned):
        raise HTTPException(status_code=400, detail="无效的任务 ID")
    return cleaned


def compute_v2_progress(job: dict[str, Any]) -> int:
    """Monotonic v2 progress: queued=5, analyzing=15, planned=40, +20 per terminal plan, terminal=100."""
    status = job.get("status")
    if status in {"completed", "partial", "failed", "cancelled"}:
        return 100
    stage = job.get("stage")
    plans = job.get("plans") or []
    if not plans:
        return 15 if stage == "analyzing" else 5
    terminal_count = sum(
        1 for p in plans if isinstance(p, dict) and p.get("image_status") in PLAN_TERMINAL_STATUSES
    )
    computed = min(100, 40 + terminal_count * 20)
    prev = int(job.get("progress") or 0)
    return max(prev, computed)


class JobStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir.resolve()
        self.uploads_dir = (self.data_dir / "uploads").resolve()
        self.results_dir = (self.data_dir / "results").resolve()
        self.private_assets_dir = (self.data_dir / "private_assets").resolve()
        self.feedback_dir = (self.data_dir / "feedback").resolve()
        self.events_dir = (self.data_dir / "events").resolve()
        self.traces_dir = (self.data_dir / "traces").resolve()
        self._locks_guard = threading.Lock()
        self._job_locks: dict[str, threading.RLock] = {}
        self.ensure_dirs()

    def ensure_dirs(self) -> None:
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.private_assets_dir.mkdir(parents=True, exist_ok=True)
        self.feedback_dir.mkdir(parents=True, exist_ok=True)
        self.events_dir.mkdir(parents=True, exist_ok=True)
        self.traces_dir.mkdir(parents=True, exist_ok=True)

    def _get_lock(self, job_id: str) -> threading.RLock:
        valid_id = validate_job_id(job_id)
        with self._locks_guard:
            lock = self._job_locks.get(valid_id)
            if lock is None:
                lock = threading.RLock()
                self._job_locks[valid_id] = lock
            return lock

    def _drop_lock(self, job_id: str) -> None:
        valid_id = validate_job_id(job_id)
        with self._locks_guard:
            self._job_locks.pop(valid_id, None)

    @contextmanager
    def job_lock(self, job_id: str) -> Iterator[None]:
        lock = self._get_lock(job_id)
        with lock:
            yield

    def job_path(self, job_id: str) -> Path:
        valid_id = validate_job_id(job_id)
        path = (self.results_dir / f"{valid_id}.json").resolve()
        if path.parent != self.results_dir:
            raise HTTPException(status_code=400, detail="无效的任务路径")
        return path

    def upload_path(self, filename: str) -> Path:
        safe_name = Path(filename).name
        if not safe_name or safe_name in (".", ".."):
            raise HTTPException(status_code=400, detail="无效的文件名")
        path = (self.uploads_dir / safe_name).resolve()
        if path.parent != self.uploads_dir:
            raise HTTPException(status_code=400, detail="无效的文件路径")
        return path

    def private_job_dir(self, job_id: str) -> Path:
        valid_id = validate_job_id(job_id)
        path = (self.private_assets_dir / valid_id).resolve()
        if path.parent != self.private_assets_dir:
            raise HTTPException(status_code=400, detail="无效的私有目录路径")
        return path

    def staging_dir(self, job_id: str) -> Path:
        job_dir = self.private_job_dir(job_id)
        path = (job_dir / "staging").resolve()
        if path.parent != job_dir:
            raise HTTPException(status_code=400, detail="无效的暂存目录路径")
        return path

    def private_asset_path(self, job_id: str, filename: str) -> Path:
        if filename not in PRIVATE_ASSET_WHITELIST:
            raise HTTPException(status_code=404, detail="请求的资源不存在")
        job_dir = self.private_job_dir(job_id)
        path = (job_dir / filename).resolve()
        if path.parent != job_dir:
            raise HTTPException(status_code=400, detail="无效的资源路径")
        return path

    def staging_image_path(self, job_id: str, plan_id: str, attempt: int) -> Path:
        safe_plan = re.sub(r"[^a-z0-9_]", "", (plan_id or "").lower())
        if not safe_plan:
            raise HTTPException(status_code=400, detail="无效的方案 ID")
        st_dir = self.staging_dir(job_id)
        st_dir.mkdir(parents=True, exist_ok=True)
        path = (st_dir / f"{safe_plan}-{int(attempt)}.png").resolve()
        if path.parent != st_dir:
            raise HTTPException(status_code=400, detail="无效的暂存文件路径")
        return path

    def _jsonl_path(self, base_dir: Path, job_id: str) -> Path:
        valid_id = validate_job_id(job_id)
        path = (base_dir / f"{valid_id}.jsonl").resolve()
        if path.parent != base_dir:
            raise HTTPException(status_code=400, detail="无效的日志路径")
        return path

    def feedback_path(self, job_id: str) -> Path:
        return self._jsonl_path(self.feedback_dir, job_id)

    def events_path(self, job_id: str) -> Path:
        return self._jsonl_path(self.events_dir, job_id)

    def traces_path(self, job_id: str) -> Path:
        return self._jsonl_path(self.traces_dir, job_id)

    def read_job(self, job_id: str) -> dict[str, Any]:
        with self.job_lock(job_id):
            path = self.job_path(job_id)
            if not path.exists():
                raise HTTPException(status_code=404, detail="任务不存在或已过期")
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise HTTPException(status_code=500, detail="任务数据读取异常") from exc

    def write_job(self, job_id: str, payload: dict[str, Any]) -> None:
        with self.job_lock(job_id):
            self.ensure_dirs()
            target = self.job_path(job_id)
            tmp = self.results_dir / f".{target.stem}.{uuid.uuid4().hex[:8]}.tmp"
            serialized = json.dumps(payload, ensure_ascii=False, indent=2)
            try:
                tmp.write_text(serialized, encoding="utf-8")
                os.replace(tmp, target)
            finally:
                if tmp.exists():
                    tmp.unlink(missing_ok=True)

    def update_job(
        self,
        job_id: str,
        mutator: Callable[[dict[str, Any]], Any],
    ) -> Optional[dict[str, Any]]:
        """Transactional read-modify-write under per-job RLock. Never resurrects deleted jobs."""
        with self.job_lock(job_id):
            path = self.job_path(job_id)
            if not path.exists():
                return None
            try:
                job = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise HTTPException(status_code=500, detail="任务数据读取异常") from exc
            mutator(job)
            self.write_job(job_id, job)
            return job

    def publish_staged_image(
        self,
        job_id: str,
        plan_id: str,
        staged_path: Path,
        *,
        image_url: str,
        patch: dict[str, Any],
        allowed_statuses: frozenset[str] = frozenset({"processing"}),
    ) -> Optional[dict[str, Any]]:
        """Atomically move staged PNG to final private asset and update plan under job lock."""
        final_filename = f"{plan_id}.png"
        final_path = self.private_asset_path(job_id, final_filename)
        with self.job_lock(job_id):
            path = self.job_path(job_id)
            if not path.exists():
                staged_path.unlink(missing_ok=True)
                return None
            try:
                job = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                staged_path.unlink(missing_ok=True)
                return None

            if job.get("status") not in allowed_statuses:
                staged_path.unlink(missing_ok=True)
                return None

            target_plan = next(
                (p for p in (job.get("plans") or []) if isinstance(p, dict) and p.get("plan_id") == plan_id),
                None,
            )
            if target_plan is None or target_plan.get("image_status") in {"ready", "cancelled"}:
                staged_path.unlink(missing_ok=True)
                return None

            final_path.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staged_path, final_path)
            try:
                target_plan.update(patch)
                target_plan["image_url"] = image_url
                job["progress"] = compute_v2_progress(job)
                self.write_job(job_id, job)
            except Exception:
                final_path.unlink(missing_ok=True)
                raise
            return job

    def clear_staging(self, job_id: str) -> None:
        with self.job_lock(job_id):
            st_dir = self.staging_dir(job_id)
            if st_dir.exists():
                shutil.rmtree(st_dir, ignore_errors=True)

    def _append_jsonl_idempotent(
        self,
        job_id: str,
        jsonl_path: Path,
        record: dict[str, Any],
        *,
        id_field: str,
        max_entries: int,
    ) -> bool:
        """Append record atomically under job lock; returns True if newly written, False if duplicate."""
        with self.job_lock(job_id):
            if not self.job_path(job_id).exists():
                raise HTTPException(status_code=404, detail="任务不存在或已过期")
            jsonl_path.parent.mkdir(parents=True, exist_ok=True)
            rec_id = str(record.get(id_field) or "")
            existing_count = 0
            if jsonl_path.exists():
                for line in jsonl_path.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    existing_count += 1
                    try:
                        parsed = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if rec_id and str(parsed.get(id_field) or "") == rec_id:
                        return False
            if existing_count >= max_entries:
                raise HTTPException(status_code=429, detail=f"单任务记录数量已达上限（{max_entries}）")
            with jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            return True

    def append_feedback(self, job_id: str, record: dict[str, Any], max_entries: int = 10) -> bool:
        return self._append_jsonl_idempotent(
            job_id,
            self.feedback_path(job_id),
            record,
            id_field="submission_id",
            max_entries=max_entries,
        )

    def append_event(self, job_id: str, record: dict[str, Any], max_entries: int = 200) -> bool:
        return self._append_jsonl_idempotent(
            job_id,
            self.events_path(job_id),
            record,
            id_field="event_id",
            max_entries=max_entries,
        )

    def append_trace(self, job_id: str, record: dict[str, Any]) -> None:
        with self.job_lock(job_id):
            if not self.job_path(job_id).exists():
                return
            path = self.traces_path(job_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_jsonl(self, path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                parsed = json.loads(line)
                if isinstance(parsed, dict):
                    rows.append(parsed)
            except json.JSONDecodeError:
                continue
        return rows

    def delete_job(self, job_id: str) -> bool:
        valid_id = validate_job_id(job_id)
        with self.job_lock(valid_id):
            path = self.job_path(valid_id)
            existed = path.exists()
            referenced_files: set[Path] = {self.upload_path(f"{valid_id}.jpg")}

            if existed:
                try:
                    job = json.loads(path.read_text(encoding="utf-8"))
                    for plan in job.get("plans") or []:
                        img_url = plan.get("image_url") if isinstance(plan, dict) else None
                        if isinstance(img_url, str) and img_url.startswith("/files/uploads/"):
                            fname = img_url.removeprefix("/files/uploads/")
                            try:
                                referenced_files.add(self.upload_path(fname))
                            except HTTPException:
                                pass
                except (OSError, json.JSONDecodeError):
                    pass
                path.unlink(missing_ok=True)

            for file_path in referenced_files:
                if file_path.exists() and file_path.parent == self.uploads_dir:
                    file_path.unlink(missing_ok=True)
                    existed = True

            priv_dir = self.private_job_dir(valid_id)
            if priv_dir.exists():
                shutil.rmtree(priv_dir, ignore_errors=True)
                existed = True

            for extra_file in (
                self.feedback_path(valid_id),
                self.events_path(valid_id),
                self.traces_path(valid_id),
            ):
                if extra_file.exists():
                    extra_file.unlink(missing_ok=True)
                    existed = True

        self._drop_lock(valid_id)
        return existed

    def recover_interrupted_v2_jobs(
        self,
        active_job_ids: Optional[set[str]] = None,
        *,
        default_retention_hours: float = 24.0,
    ) -> int:
        """Mark orphaned queued/processing v2 jobs as failed on startup and clear staging."""
        self.ensure_dirs()
        active = active_job_ids or set()
        now = int(time.time())
        retention = default_retention_hours if default_retention_hours > 0 else 24.0
        recovered = 0

        for result_file in list(self.results_dir.glob("*.json")):
            stem = result_file.stem
            if not JOB_ID_RE.match(stem) or stem in active:
                continue

            def _recover(job: dict[str, Any]) -> None:
                nonlocal recovered
                if job.get("pipeline_version") != "v2":
                    return
                if job.get("status") not in {"queued", "processing"}:
                    return
                job["status"] = "failed"
                job["stage"] = "interrupted"
                job["progress"] = 100
                job["error"] = "服务重启导致分析中断，请重新上传照片。"
                job["completed_at"] = now
                job["expires_at"] = int(now + retention * 3600)
                for plan in job.get("plans") or []:
                    if isinstance(plan, dict) and plan.get("image_status") not in PLAN_TERMINAL_STATUSES:
                        plan["image_status"] = "failed"
                        plan["image_note"] = "服务重启中断，未继续生成"
                recovered += 1

            before = recovered
            self.update_job(stem, _recover)
            if recovered > before:
                self.clear_staging(stem)

        return recovered

    def cleanup_expired(
        self,
        retention_hours: float,
        *,
        active_job_ids: Optional[set[str]] = None,
    ) -> int:
        """Remove expired v2 jobs (by expires_at) and v1 jobs/uploads (by retention_hours > 0)."""
        self.ensure_dirs()
        active = active_job_ids or set()
        now = time.time()
        v1_cutoff = now - (retention_hours * 3600.0) if retention_hours > 0 else None
        removed = 0

        # 1. Inspect job result JSONs
        for result_file in list(self.results_dir.glob("*.json")):
            stem = result_file.stem
            if stem in active:
                continue
            if not JOB_ID_RE.match(stem):
                if v1_cutoff is not None:
                    try:
                        if result_file.stat().st_mtime < v1_cutoff:
                            result_file.unlink(missing_ok=True)
                            removed += 1
                    except OSError:
                        pass
                continue

            try:
                job = json.loads(result_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                job = {}

            is_v2 = isinstance(job, dict) and job.get("pipeline_version") == "v2"
            if is_v2:
                if job.get("status") in {"queued", "processing"}:
                    continue
                expires_at = job.get("expires_at")
                if isinstance(expires_at, (int, float)) and now >= float(expires_at):
                    if self.delete_job(stem):
                        removed += 1
                elif expires_at is None:
                    # Fallback safety for terminal v2 records without expires_at
                    fallback_cutoff = now - (max(retention_hours, 24.0) * 3600.0)
                    try:
                        if result_file.stat().st_mtime < fallback_cutoff:
                            if self.delete_job(stem):
                                removed += 1
                    except OSError:
                        continue
            elif v1_cutoff is not None:
                try:
                    if result_file.stat().st_mtime < v1_cutoff:
                        if self.delete_job(stem):
                            removed += 1
                except OSError:
                    continue

        # 2. Clean stale temp files
        tmp_cutoff = now - 3600.0 if v1_cutoff is None else v1_cutoff
        for tmp_file in list(self.results_dir.glob(".*.tmp")):
            try:
                if tmp_file.stat().st_mtime < tmp_cutoff:
                    tmp_file.unlink(missing_ok=True)
            except OSError:
                continue

        # 3. Clean orphan v2 private asset directories & jsonl files whose job JSON is gone
        for priv_entry in list(self.private_assets_dir.iterdir()):
            if not priv_entry.is_dir() or priv_entry.name in active:
                continue
            if JOB_ID_RE.match(priv_entry.name) and not self.job_path(priv_entry.name).exists():
                shutil.rmtree(priv_entry, ignore_errors=True)
                removed += 1

        for extra_dir in (self.feedback_dir, self.events_dir, self.traces_dir):
            for jf in list(extra_dir.glob("*.jsonl")):
                stem = jf.stem
                if stem in active:
                    continue
                if JOB_ID_RE.match(stem) and not self.job_path(stem).exists():
                    jf.unlink(missing_ok=True)
                    removed += 1

        # 4. Clean expired orphan v1 uploads when retention_hours > 0
        if v1_cutoff is not None:
            for upload_file in list(self.uploads_dir.iterdir()):
                if not upload_file.is_file() or upload_file.name.startswith("."):
                    continue
                try:
                    if upload_file.stat().st_mtime < v1_cutoff:
                        upload_file.unlink(missing_ok=True)
                        removed += 1
                except OSError:
                    continue

        return removed
