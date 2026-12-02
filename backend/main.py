from __future__ import annotations

import asyncio
import base64
from contextlib import asynccontextmanager
import io
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any, Optional
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import httpx
from PIL import Image, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

from matcher import build_plans  # noqa: E402
from models import normalize_profile, parse_llm_json  # noqa: E402
from storage import JobStore, validate_job_id  # noqa: E402

Image.MAX_IMAGE_PIXELS = 40_000_000  # Guard against decompression bombs
MIN_IMAGE_DIMENSION = 64
UPLOAD_CHUNK_SIZE = 64 * 1024
ALLOWED_GOALS = {"更清爽", "更成熟", "更有氛围", "让 AI 推荐"}
_URL_RE = re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE)
_SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+[A-Za-z0-9._\-]+)", re.IGNORECASE)

store = JobStore(ROOT / "data")
ACTIVE_TASKS: dict[str, asyncio.Task[None]] = {}


def setting(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def bool_setting(name: str, default: bool = False) -> bool:
    raw = setting(name, "")
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def mock_vision_enabled() -> bool:
    return bool_setting("STYLE_AI_MOCK_VISION", default=False)


def image_gen_enabled() -> bool:
    return bool_setting("STYLE_AI_ENABLE_IMAGE_GEN", default=False) and bool(setting("STYLE_AI_IMAGE_MODEL"))


def configured() -> bool:
    if mock_vision_enabled():
        return True
    return bool(setting("STYLE_AI_BASE_URL") and setting("STYLE_AI_API_KEY"))


def retention_hours() -> float:
    raw = setting("STYLE_AI_RETENTION_HOURS", "0")
    try:
        return max(0.0, float(raw))
    except ValueError:
        return 0.0


def sanitize_error(exc: BaseException) -> str:
    """Return a concise user-safe error summary without leaking URLs, keys, or raw JSON dumps."""
    if isinstance(exc, httpx.TimeoutException):
        return "上游 AI 服务响应超时，请稍后重试。"
    if isinstance(exc, httpx.ConnectError):
        return "无法连接上游 AI 服务，请检查网络或代理配置。"
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        if code in (401, 403):
            return f"上游 AI 服务鉴权或权限受限（HTTP {code}）。"
        if code == 404:
            return "上游模型或接口不存在（HTTP 404），请检查模型配置。"
        if code == 429:
            return "上游 AI 服务请求过于频繁或额度不足（HTTP 429）。"
        if code >= 500:
            return f"上游 AI 服务暂时不可用（HTTP {code}），请稍后重试。"
        return f"上游 AI 服务请求失败（HTTP {code}）。"

    msg = str(exc).strip() or type(exc).__name__
    msg = _SECRET_RE.sub("[REDACTED]", msg)
    msg = _URL_RE.sub("[UPSTREAM_URL]", msg)
    if len(msg) > 180:
        msg = msg[:180] + "…"
    return msg


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.ensure_dirs()
    hours = retention_hours()
    if hours > 0:
        store.cleanup_expired(hours)
    timeout = httpx.Timeout(90.0, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        app.state.http_client = client
        yield
        for task in list(ACTIVE_TASKS.values()):
            task.cancel()
        if ACTIVE_TASKS:
            await asyncio.gather(*ACTIVE_TASKS.values(), return_exceptions=True)
        ACTIVE_TASKS.clear()


app = FastAPI(title="Style AI API", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
# Only expose uploads directory, never raw job JSONs in data/results
app.mount("/files/uploads", StaticFiles(directory=str(store.uploads_dir)), name="uploads")


def _get_http_client(app_instance: FastAPI) -> Optional[httpx.AsyncClient]:
    return getattr(app_instance.state, "http_client", None)


def image_data_uri(path: Path) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build_mock_profile(image_path: Path) -> dict[str, Any]:
    """Deterministic local fallback profile based on basic image statistics for offline testing."""
    with Image.open(image_path) as img:
        gray = img.convert("L")
        stat = ImageStat.Stat(gray)
        mean_luma = stat.mean[0]
        stddev_luma = stat.stddev[0]

    contrast = "high" if stddev_luma >= 58 else "medium" if stddev_luma >= 38 else "low"
    lighting = "明亮自然光" if mean_luma >= 150 else "柔和室内光线" if mean_luma >= 95 else "偏暗室内光"
    limitations = ["当前使用本地离线模拟分析模式"]
    if mean_luma < 85:
        limitations.append("画面整体偏暗，细节识别置信度略降")

    return normalize_profile(
        {
            "face": {"shape": "oval", "jaw_presence": "medium", "cheekbone_presence": "medium"},
            "features": {
                "visual_weight": "medium_high" if contrast == "high" else "medium",
                "contrast": contrast,
                "softness": "medium",
                "brow_presence": "medium",
                "eye_presence": "medium",
            },
            "hair": {
                "density": "high",
                "texture": "straight_slight_wave",
                "length": "medium",
                "current_style": "自然日常短中发",
            },
            "photo_quality": {
                "lighting": lighting,
                "angle": "front",
                "confidence": 0.84 if mean_luma >= 85 else 0.62,
            },
            "limitations": limitations,
        }
    ).model_dump()


async def call_vision(image: Path, client: Optional[httpx.AsyncClient] = None) -> dict[str, Any]:
    if mock_vision_enabled():
        await asyncio.sleep(0.15)
        return build_mock_profile(image)

    base_url = setting("STYLE_AI_BASE_URL").rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        raise ValueError("STYLE_AI_BASE_URL 缺少 http/https 协议前缀")

    schema = json.loads((ROOT.parent / "schemas" / "style-profile.schema.json").read_text(encoding="utf-8"))
    prompt = (
        "请严格按照给定的 JSON Schema 输出单个 JSON 对象，不要包含 Markdown 代码块或多余文字。"
        "保守客观地分析可见发型与面部比例特征，不确定时枚举字段填 unknown，不要推断敏感属性。"
        "其中 current_style、lighting、limitations 请使用简明自然的简体中文描述。"
        f"Schema: {json.dumps(schema, ensure_ascii=False)}"
    )
    payload = {
        "model": setting("STYLE_AI_VISION_MODEL", "gpt-4o-mini"),
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_data_uri(image)}},
                ],
            }
        ],
    }

    headers = {"Authorization": f"Bearer {setting('STYLE_AI_API_KEY')}"}
    if client is not None:
        response = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
    else:
        async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=15.0)) as temp_client:
            response = await temp_client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()

    body = response.json()
    choices = body.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        raise ValueError("视觉模型响应缺少 choices 字段")
    content = (choices[0].get("message") or {}).get("content") or ""
    parsed = parse_llm_json(content)
    return normalize_profile(parsed).model_dump()


async def call_image(
    image: Path,
    plan: dict[str, Any],
    index: int,
    client: Optional[httpx.AsyncClient] = None,
) -> str:
    base_url = setting("STYLE_AI_BASE_URL").rstrip("/")
    prompt = (
        "Preserve identity, facial proportions, age, ethnicity and natural skin texture. "
        f"Apply hairstyle: {plan['components']['hairstyle']}. "
        f"Hair color: {plan['components']['hair_color']}. "
        f"Eyewear: {plan['components']['eyewear']}. "
        f"Outfit: {plan['components']['outfit']}. "
        f"Overall direction: {plan['name']}. "
        "Do not beautify excessively or change facial structure."
    )
    image_bytes = image.read_bytes()
    data = {
        "model": setting("STYLE_AI_IMAGE_MODEL"),
        "prompt": prompt,
        "size": "1024x1024",
        "n": "1",
    }
    headers = {"Authorization": f"Bearer {setting('STYLE_AI_API_KEY')}"}

    async def _send(http: httpx.AsyncClient) -> httpx.Response:
        resp: Optional[httpx.Response] = None
        for attempt in range(3):
            files = {"image": (image.name, image_bytes, "image/jpeg")}
            resp = await http.post(f"{base_url}/images/edits", headers=headers, data=data, files=files)
            if resp.status_code not in (502, 503, 504) or attempt == 2:
                return resp
            await asyncio.sleep(2 ** attempt)
        assert resp is not None
        return resp

    if client is not None:
        response = await _send(client)
    else:
        async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=20.0)) as temp_client:
            response = await _send(temp_client)

    response.raise_for_status()
    try:
        body = response.json()
    except ValueError as exc:
        raise RuntimeError(f"图像服务返回了非 JSON 响应（HTTP {response.status_code}）") from exc

    items = body.get("data") or body.get("output") or []
    if isinstance(items, dict):
        items = [items]
    if not items:
        raise RuntimeError("图像服务响应未包含图像数据")

    item = items[0]
    if item.get("b64_json"):
        output = store.upload_path(f"{uuid.uuid4()}.png")
        output.write_bytes(base64.b64decode(item["b64_json"]))
        return f"/files/uploads/{output.name}"

    url = item.get("url") or item.get("image_url")
    if isinstance(url, str) and url.startswith(("http://", "https://", "/files/uploads/")):
        return url
    raise RuntimeError("图像服务响应缺少有效的图像地址")


async def process_job(
    job_id: str,
    image_path: Path,
    goal: str,
    strength: int,
    client: Optional[httpx.AsyncClient] = None,
) -> None:
    try:
        job = store.read_job(job_id)
        job.update(status="processing", progress=15, stage="analyzing")
        store.write_job(job_id, job)

        profile = await call_vision(image_path, client=client)

        job = store.read_job(job_id)
        job.update(progress=45, stage="matching", profile=profile)
        store.write_job(job_id, job)

        plans = build_plans(profile, goal=goal, strength=strength)

        if image_gen_enabled():
            job.update(progress=60, stage="generating_images")
            store.write_job(job_id, job)
            semaphore = asyncio.Semaphore(2)
            completed_count = 0

            async def _gen_one(idx: int, plan_item: dict[str, Any]) -> None:
                nonlocal completed_count
                async with semaphore:
                    try:
                        plan_item["image_url"] = await call_image(image_path, plan_item, idx, client=client)
                    except asyncio.CancelledError:
                        raise
                    except Exception as img_err:
                        plan_item["image_url"] = None
                        plan_item["image_note"] = f"效果图暂未生成：{sanitize_error(img_err)}"
                    completed_count += 1
                    job["progress"] = 60 + int(completed_count * 9)
                    store.write_job(job_id, job)

            await asyncio.gather(*(_gen_one(i, p) for i, p in enumerate(plans)))

        job.update(
            status="completed",
            progress=100,
            stage="ready",
            plans=plans,
            image_generation_enabled=image_gen_enabled(),
            completed_at=int(time.time()),
        )
        store.write_job(job_id, job)
    except asyncio.CancelledError:
        try:
            job = store.read_job(job_id)
            job.update(status="cancelled", stage="cancelled", error="任务已取消")
            store.write_job(job_id, job)
        except HTTPException:
            pass
        raise
    except Exception as exc:
        try:
            job = store.read_job(job_id)
            job.update(status="failed", stage="error", error=sanitize_error(exc))
            store.write_job(job_id, job)
        except HTTPException:
            pass
    finally:
        ACTIVE_TASKS.pop(job_id, None)


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    buf = bytearray()
    while True:
        chunk = await upload.read(UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise HTTPException(status_code=413, detail=f"图片超过大小限制（最大 {max_bytes // (1024 * 1024)}MB）")
    if not buf:
        raise HTTPException(status_code=400, detail="上传的图片文件为空")
    return bytes(buf)


def _normalize_and_save_photo(raw: bytes, destination: Path) -> None:
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(raw)) as opened:
            transposed = ImageOps.exif_transpose(opened)
            width, height = transposed.size
            if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
                raise HTTPException(
                    status_code=422,
                    detail=f"图片分辨率过低（至少需要 {MIN_IMAGE_DIMENSION}×{MIN_IMAGE_DIMENSION} 像素）",
                )
            rgb = transposed.convert("RGB")
            rgb.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
            destination.parent.mkdir(parents=True, exist_ok=True)
            rgb.save(destination, "JPEG", quality=92, optimize=True)
    except HTTPException:
        raise
    except Image.DecompressionBombError as exc:
        raise HTTPException(status_code=413, detail="图片像素尺寸过大，请压缩后重试") from exc
    except Exception as exc:
        raise HTTPException(status_code=415, detail="图片格式无法解析，请上传有效的 JPG / PNG / WebP 照片") from exc


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "configured": configured(),
        "image_generation_enabled": image_gen_enabled(),
        "mock_vision": mock_vision_enabled(),
    }


@app.post("/api/jobs")
async def create_job(
    request: Request,
    photo: UploadFile = File(...),
    goal: str = Form("让 AI 推荐"),
    strength: int = Form(3, ge=1, le=5),
) -> dict[str, str]:
    if not configured():
        raise HTTPException(status_code=503, detail="AI 服务尚未配置，请先填写 backend/.env")

    if not photo.content_type or not photo.content_type.startswith("image/"):
        raise HTTPException(status_code=415, detail="请上传图片文件")

    normalized_goal = (goal or "让 AI 推荐").strip()
    if normalized_goal not in ALLOWED_GOALS:
        normalized_goal = "让 AI 推荐"

    hours = retention_hours()
    if hours > 0:
        store.cleanup_expired(hours)

    max_mb = max(1, int(setting("STYLE_AI_MAX_IMAGE_MB", "10") or "10"))
    raw = await _read_upload_bounded(photo, max_mb * 1024 * 1024)

    job_id = uuid.uuid4().hex
    image_path = store.upload_path(f"{job_id}.jpg")
    _normalize_and_save_photo(raw, image_path)

    store.write_job(
        job_id,
        {
            "id": job_id,
            "status": "queued",
            "progress": 5,
            "stage": "queued",
            "goal": normalized_goal,
            "strength": strength,
            "created_at": int(time.time()),
        },
    )

    client = _get_http_client(request.app)
    task = asyncio.create_task(process_job(job_id, image_path, normalized_goal, strength, client=client))
    ACTIVE_TASKS[job_id] = task
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str) -> dict[str, Any]:
    job = store.read_job(job_id)
    return {key: job[key] for key in ("id", "status", "progress", "stage", "error") if key in job}


@app.post("/api/jobs/{job_id}/cancel")
async def cancel_job(job_id: str) -> dict[str, Any]:
    valid_id = validate_job_id(job_id)
    job = store.read_job(valid_id)
    task = ACTIVE_TASKS.pop(valid_id, None)
    if task and not task.done():
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    if job.get("status") in {"queued", "processing"}:
        job.update(status="cancelled", stage="cancelled", error="任务已取消")
        store.write_job(valid_id, job)
    return {"id": valid_id, "status": job.get("status", "cancelled")}


@app.get("/api/results/{job_id}")
def result(job_id: str) -> dict[str, Any]:
    job = store.read_job(job_id)
    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail="任务尚未完成")
    return job


@app.delete("/api/jobs/{job_id}")
@app.delete("/api/results/{job_id}")
async def delete_result(job_id: str) -> dict[str, Any]:
    valid_id = validate_job_id(job_id)
    task = ACTIVE_TASKS.pop(valid_id, None)
    if task and not task.done():
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    deleted = store.delete_job(valid_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="任务不存在或已删除")
    return {"ok": True, "deleted": valid_id}


MVP_DIR = ROOT.parent / "mvp"
if MVP_DIR.exists():
    app.mount("/", StaticFiles(directory=str(MVP_DIR), html=True), name="frontend")
