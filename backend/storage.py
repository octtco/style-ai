from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException

JOB_ID_RE = re.compile(r"^[a-f0-9]{32}$")


def validate_job_id(job_id: str) -> str:
    cleaned = (job_id or "").strip().lower()
    if not JOB_ID_RE.match(cleaned):
        raise HTTPException(status_code=400, detail="无效的任务 ID")
    return cleaned


class JobStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir.resolve()
        self.uploads_dir = (self.data_dir / "uploads").resolve()
        self.results_dir = (self.data_dir / "results").resolve()
        self.ensure_dirs()

    def ensure_dirs(self) -> None:
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)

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

    def read_job(self, job_id: str) -> dict[str, Any]:
        path = self.job_path(job_id)
        if not path.exists():
            raise HTTPException(status_code=404, detail="任务不存在或已过期")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=500, detail="任务数据读取异常") from exc

    def write_job(self, job_id: str, payload: dict[str, Any]) -> None:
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

    def delete_job(self, job_id: str) -> bool:
        path = self.job_path(job_id)
        existed = path.exists()
        referenced_files: set[Path] = {self.upload_path(f"{validate_job_id(job_id)}.jpg")}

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

        return existed

    def cleanup_expired(self, retention_hours: float) -> int:
        """Remove job records and uploads older than retention_hours. <= 0 disables cleanup."""
        if retention_hours <= 0:
            return 0
        self.ensure_dirs()
        cutoff = time.time() - (retention_hours * 3600.0)
        removed = 0

        # 1. Remove expired job result JSONs and their linked images
        for result_file in list(self.results_dir.glob("*.json")):
            try:
                if result_file.stat().st_mtime < cutoff:
                    stem = result_file.stem
                    if JOB_ID_RE.match(stem):
                        if self.delete_job(stem):
                            removed += 1
                    else:
                        result_file.unlink(missing_ok=True)
                        removed += 1
            except OSError:
                continue

        # 2. Clean up stale temp files and orphan uploads older than cutoff
        for tmp_file in list(self.results_dir.glob(".*.tmp")):
            try:
                if tmp_file.stat().st_mtime < cutoff:
                    tmp_file.unlink(missing_ok=True)
            except OSError:
                continue

        for upload_file in list(self.uploads_dir.iterdir()):
            if not upload_file.is_file() or upload_file.name.startswith("."):
                continue
            try:
                if upload_file.stat().st_mtime < cutoff:
                    upload_file.unlink(missing_ok=True)
                    removed += 1
            except OSError:
                continue

        return removed
