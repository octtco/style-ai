from __future__ import annotations

import argparse
import asyncio
import base64
from dataclasses import dataclass
import hashlib
import json
import logging
import os
from pathlib import Path
import random
import re
import sys
import time
from typing import Any, Callable, Optional

import httpx
from jsonschema import Draft202012Validator

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from image_providers import (  # noqa: E402
    ImageConfig,
    ImageProviderError,
    generate_image,
    parse_allowed_hosts,
)
from models import parse_llm_json  # noqa: E402
from prompt_builder import (  # noqa: E402
    DEFAULT_MALE_CATALOG_PATH,
    HAIR_LENGTH_ORDER,
    build_component_details,
    build_image_prompt,
    expected_qc_eyewear_state,
    get_male_catalog,
    project_catalog_for_planner,
)
from storage import JobStore, PLAN_TERMINAL_STATUSES, compute_v2_progress  # noqa: E402

logger = logging.getLogger("style_ai.v2")

DEFAULT_V2_SCHEMA_PATH = ROOT_DIR.parent / "schemas" / "v2-plan.schema.json"
PLAN_IDS: tuple[str, ...] = ("daily", "advance", "breakthrough")
V2_GOALS: dict[str, str] = {
    "clean": "变得干净清爽",
    "mature": "变得成熟有气质",
    "breakthrough": "明显改变现在的形象",
    "discover": "帮我发现潜力",
}
V2_COHORTS = frozenset({"active_makeover", "style_explorer", "unknown"})
QC_DEFECT_REASONS = frozenset({"identity_drift", "appearance_drift", "eyewear_artifact", "severe_artifact"})
FEEDBACK_ISSUES = frozenset(
    {
        "identity_drift",
        "unattractive",
        "too_generic",
        "too_similar",
        "unrealistic",
        "analysis_wrong",
        "unclear_instructions",
        "other",
    }
)
EVENT_REQUIRES_PLAN: dict[str, bool] = {
    "report_viewed": False,
    "plan_viewed": True,
    "image_downloaded": True,
    "comparison_downloaded": False,
    "decision_card_downloaded": False,
    "barber_card_downloaded": True,
}

_URL_RE = re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE)
_SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+[A-Za-z0-9._\-]+)", re.IGNORECASE)

V2_PLANNER_SYSTEM_PROMPT = """你是 Style AI 的资深男士个人形象顾问与造型策划师。

你的职责不是判断一个人长得好不好看，也不是给人脸分类或打颜值分。
你的职责是在保留本人真实身份和面部特征的前提下，
发现当前造型可以优化的地方，设计令人愿意尝试的整体形象方案。

你的主要目标是：
1. 让用户看到图片后仍然认为那是自己。
2. 提供有审美、有个性、明显区别于通用模板的造型方向。
3. 让用户发现此前没有考虑过的个人形象潜力。
4. 让至少一套方案具备较低的现实实施门槛。

你必须同时完成当前造型诊断与三套造型规划。

【观察规则】
只描述照片中可以观察到的信息。
将观察事实与可能的视觉效果明确区分。
不要推断用户的族群、健康状况、职业、收入、性取向、性格、社会地位或其他无法从照片可靠判断的信息。
不要使用颜值评分、科学适配度百分比、未经测量的面部比例或精确毫米数。
光线、遮挡、拍摄角度不足时，将相应信息标为 unknown，或者写入 limitations。
不要从刘海下面猜测真实发际线。
不要把短发自动等同于低发量。
不要从单张正面照推断真实后脑勺形状。
不要保证照片中的肤色等于真实自然光肤色。
如果照片没有清晰可辨的人像，或者存在多个人而无法确定改造对象，将 photo_quality 设为 unusable，并在 limitations 中说明需要重新上传照片。
不允许以制造外貌焦虑的方式促使用户改变，不要贬低用户原来的长相。

【当前造型诊断】
首先观察用户当前的：
- 发型结构、顶部体积、轮廓和可见发长。
- 眼镜是否存在，以及镜框的视觉重量。
- 上衣领口、近脸配色与整体协调性。
- 面部可见轮廓和造型中值得发挥的特点。
输出一段简洁的整体诊断；给出 1 至 3 项具体观察（唯一 ID：obs_1 / obs_2 / obs_3）并提出潜力方向；给出 1 至 3 项可以发挥的个人特点。

【造型规划】
使用提供的已策展组件库，生成且仅生成以下三个方案：
- daily：日常升级。保留较多用户当前造型基础，追求自然、干净和容易实施。
- advance：气质进阶。通过发型、镜框、上衣中具有意义的组合变化，提高整体协调性和造型完成度。
- breakthrough：潜力突破。在保持本人身份的前提下，尝试更具辨识度、更有视觉反差的造型。可以大胆，但不能随意增加用户不具备的发量、改变发际线或虚构现实可行性。

每套方案必须明确回应至少一项前面的观察（通过 addresses 引用真实存在的观察 ID）。
三套方案应当具有不同的设计意图和可见差异，不得只改名称、关键词或上衣颜色来冒充三个方案。
只能选择组件库中真实存在的 hairstyle、eyewear 和 outfit ID，不得自行创造组件 ID 或输出自定义英文生图 Prompt。
不要默认改变用户真实发色，保留自然发际线、发量基础及可见头型。
如果目标发型需要明显更长的头发、烫发或现场判断，必须通过 feasibility 明确说明；需要留长的造型只能作为未来改造方向，不能宣称当前立刻剪发就能实现。
如果用户原有镜框与整体造型协调，优先考虑保留原镜框（keep_original），避免制造不必要的消费和实施成本。
原图没有佩戴眼镜（wears_glasses 为 no）时，严禁选择 keep_original，且 daily 方案优先保持不戴眼镜（none），除非用户目标具有明确的配饰需求。
摘镜仅表示造型展示，不得把摘镜方案描述为可以直接替代视力矫正的现实方案。

【主推方案】
根据用户选择的目标、当前造型与现实可行性，在三个方案中选择一个 recommended_plan_id。
主推不是唯一正确答案，不要默认永远选择 daily。如果用户明确追求突破，可以主推 breakthrough；如果用户没有明确目标，选择综合表现最好的方向并说明实际取舍。

【现实改造指南】
每个方案必须包括：
- 理发师可以理解的顶部、两侧、刘海、后区处理建议；
- 日常打理建议与需要理发师现场确认的事项；
- 1 至 3 个按优先级排列的现实改造步骤与大致成本等级（free/low/medium/high/unknown）。
看不到的后区只能给结构方向和现场确认要求，不得编造精确推剪毫米数、烫发参数或真实侧后视图。

【输出语言与格式】
除 visual_intent 使用简洁英文、所有标识使用约定枚举外，用户可见内容使用自然简体中文。
visual_intent 只描述整体审美目标，不得附带发型、眼镜、衣服的额外编辑指令。
严格按提供的 JSON Schema 返回一个 JSON 对象，不要输出 Markdown 代码围栏、额外说明、适配度分数或内部推理过程。"""

V2_PLANNER_USER_TEMPLATE = """用户本次改造目标：
{goal_id} — {goal_label}

以下是本次可使用的已策展造型组件库。只能使用该目录中的组件 ID，必须尊重每项组件的实施条件与限制：
{catalog_json}

以下是必须遵守的输出 JSON Schema：
{plan_schema_json}

请根据随本消息提供的用户原始照片，完成当前造型诊断和三个完整的男士整体形象改造方案。
先完成可见事实的观察，再进行造型决策；确保每套方案回应实际观察，不要套用同一段通用理由。
返回符合 Schema 的单个 JSON 对象。"""

QC_SYSTEM_PROMPT = """You are a conservative quality inspector for a personal styling image-editing product.

Compare the original portrait with the generated portrait.
The first image is the original reference.
The second image is the generated result.

The generated result is allowed to change hairstyle, eyewear, upper-body clothing, background and lighting.

Only reject a result for a clearly visible severe problem:
- identity_drift: The generated person has obviously different facial geometry or recognizable facial features from the original person.
- appearance_drift: The generated result substantially changes the person's apparent age or overall recognizable personal appearance beyond the requested styling edit.
- eyewear_artifact: There are overlapping glasses, duplicated frames, visibly broken glasses, or a clear mismatch with the required final eyewear state.
- severe_artifact: There is severe visible anatomical distortion, incoherent hair geometry, or major rendering corruption.

Do not reject normal hairstyle changes, minor lighting changes, small expression differences, or subjective styling preferences.
Do not judge attractiveness. Do not assign numerical identity or beauty scores. Do not infer sensitive personal characteristics.
If a severe problem cannot be established from the images, return uncertain rather than inventing a failure.

Return exactly one JSON object with:
- decision: pass, reject, or uncertain
- reason: none, identity_drift, appearance_drift, eyewear_artifact, severe_artifact, or insufficient_evidence

No additional text."""


def _env_str(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env_str(name, "")
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def _env_float(name: str, default: float) -> float:
    raw = _env_str(name, "")
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = _env_str(name, "")
    if not raw:
        return default
    try:
        return max(minimum, int(raw))
    except ValueError:
        return default


def sanitize_v2_error(exc: BaseException) -> str:
    if isinstance(exc, ImageProviderError):
        msg = str(exc)
    elif isinstance(exc, httpx.TimeoutException):
        return "上游 AI 服务响应超时，请稍后重试。"
    elif isinstance(exc, httpx.ConnectError):
        return "无法连接上游 AI 服务，请检查网络或配置。"
    elif isinstance(exc, httpx.HTTPStatusError):
        return f"上游 AI 服务请求失败（HTTP {exc.response.status_code}）。"
    else:
        msg = str(exc).strip() or type(exc).__name__
    msg = _SECRET_RE.sub("[REDACTED]", msg)
    msg = _URL_RE.sub("[UPSTREAM_URL]", msg)
    if len(msg) > 180:
        msg = msg[:180] + "…"
    return msg


def _image_to_data_uri(path: Path, mime: str = "image/jpeg") -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


@dataclass(frozen=True)
class V2Config:
    vision_base_url: str
    vision_api_key: str
    vision_model: str
    vision_json_mode: str
    vision_timeout_seconds: float
    vision_fallback_source: str
    image_gen_enabled: bool
    image_config: ImageConfig
    qc_enabled: bool
    qc_base_url: str
    qc_api_key: str
    qc_model: str
    qc_timeout_seconds: float
    mock_vision: bool
    max_active_jobs: int
    image_concurrency: int
    job_timeout_seconds: float
    retention_hours: float
    trace_prompts: bool
    catalog_digest: str


def load_v2_config(catalog_path: Path = DEFAULT_MALE_CATALOG_PATH) -> V2Config:
    _, _, catalog_digest = get_male_catalog(catalog_path)

    base_url = _env_str("STYLE_AI_BASE_URL")
    api_key = _env_str("STYLE_AI_API_KEY")
    base_vision_model = _env_str("STYLE_AI_VISION_MODEL")

    v2_vision_base = _env_str("STYLE_AI_V2_VISION_BASE_URL") or base_url
    v2_vision_key = _env_str("STYLE_AI_V2_VISION_API_KEY") or api_key
    explicit_v2_model = _env_str("STYLE_AI_V2_VISION_MODEL")
    if explicit_v2_model:
        v2_vision_model = explicit_v2_model
        vision_fallback_source = "STYLE_AI_V2_VISION_MODEL"
    elif base_vision_model:
        v2_vision_model = base_vision_model
        vision_fallback_source = "STYLE_AI_VISION_MODEL"
    else:
        v2_vision_model = "gpt-4o-mini"
        vision_fallback_source = "default_fallback"

    vision_json_mode = _env_str("STYLE_AI_V2_VISION_JSON_MODE", "json_object").lower()
    if vision_json_mode not in {"json_object", "json_schema", "prompt_only"}:
        vision_json_mode = "json_object"

    image_base = _env_str("STYLE_AI_IMAGE_BASE_URL") or base_url
    image_key = _env_str("STYLE_AI_IMAGE_API_KEY") or api_key
    image_model = _env_str("STYLE_AI_IMAGE_MODEL")
    image_protocol = _env_str("STYLE_AI_IMAGE_PROTOCOL", "images_edits").lower()
    if image_protocol not in {"images_edits", "chat_image"}:
        image_protocol = "images_edits"
    image_size = _env_str("STYLE_AI_IMAGE_SIZE", "1024x1024")
    image_quality = _env_str("STYLE_AI_IMAGE_QUALITY") or None
    image_timeout = max(5.0, _env_float("STYLE_AI_IMAGE_TIMEOUT_SECONDS", 90.0))
    image_max_mb = max(1, _env_int("STYLE_AI_IMAGE_MAX_OUTPUT_MB", 15))
    allowed_hosts = parse_allowed_hosts(_env_str("STYLE_AI_IMAGE_ALLOWED_DOWNLOAD_HOSTS"))
    image_gen_enabled = _env_bool("STYLE_AI_ENABLE_IMAGE_GEN", False) and bool(image_model)

    qc_enabled = _env_bool("STYLE_AI_QC_ENABLED", True)
    qc_base = _env_str("STYLE_AI_QC_BASE_URL") or v2_vision_base
    qc_key = _env_str("STYLE_AI_QC_API_KEY") or v2_vision_key
    qc_model = _env_str("STYLE_AI_QC_MODEL") or v2_vision_model
    qc_timeout = max(2.0, _env_float("STYLE_AI_QC_TIMEOUT_SECONDS", 8.0))

    raw_retention = _env_float("STYLE_AI_RETENTION_HOURS", 24.0)
    retention_hours = raw_retention if raw_retention > 0 else 24.0

    return V2Config(
        vision_base_url=v2_vision_base,
        vision_api_key=v2_vision_key,
        vision_model=v2_vision_model,
        vision_json_mode=vision_json_mode,
        vision_timeout_seconds=max(5.0, _env_float("STYLE_AI_V2_VISION_TIMEOUT_SECONDS", 45.0)),
        vision_fallback_source=vision_fallback_source,
        image_gen_enabled=image_gen_enabled,
        image_config=ImageConfig(
            base_url=image_base,
            api_key=image_key,
            model=image_model,
            protocol=image_protocol,
            size=image_size,
            quality=image_quality,
            timeout_seconds=image_timeout,
            max_output_bytes=image_max_mb * 1024 * 1024,
            allowed_download_hosts=allowed_hosts,
        ),
        qc_enabled=qc_enabled,
        qc_base_url=qc_base,
        qc_api_key=qc_key,
        qc_model=qc_model,
        qc_timeout_seconds=qc_timeout,
        mock_vision=_env_bool("STYLE_AI_MOCK_VISION", False),
        max_active_jobs=_env_int("STYLE_AI_V2_MAX_ACTIVE_JOBS", 2),
        image_concurrency=_env_int("STYLE_AI_V2_IMAGE_CONCURRENCY", 3),
        job_timeout_seconds=max(10.0, _env_float("STYLE_AI_V2_JOB_TIMEOUT_SECONDS", 300.0)),
        retention_hours=retention_hours,
        trace_prompts=_env_bool("STYLE_AI_V2_TRACE_PROMPTS", False),
        catalog_digest=catalog_digest,
    )


def is_v2_configured(config: Optional[V2Config] = None) -> bool:
    cfg = config or load_v2_config()
    if cfg.mock_vision:
        return True
    vision_ok = bool(cfg.vision_base_url and cfg.vision_api_key and cfg.vision_model)
    if not vision_ok:
        return False
    if cfg.image_gen_enabled:
        return bool(cfg.image_config.base_url and cfg.image_config.api_key and cfg.image_config.model)
    return True


def load_v2_schema(schema_path: Path = DEFAULT_V2_SCHEMA_PATH) -> tuple[dict[str, Any], Draft202012Validator]:
    schema_dict = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema_dict)
    return schema_dict, validator


def validate_and_normalize_v2_plan(
    raw_result: dict[str, Any],
    catalog_index: dict[str, dict[str, dict[str, Any]]],
    schema_path: Path = DEFAULT_V2_SCHEMA_PATH,
) -> dict[str, Any]:
    """Validate VLM output against v2-plan.schema.json + deterministic business rules."""
    if not isinstance(raw_result, dict):
        raise ValueError("规划输出必须是 JSON 对象")

    _, validator = load_v2_schema(schema_path)
    errors = sorted(validator.iter_errors(raw_result), key=lambda err: list(err.absolute_path))
    if errors:
        first = errors[0]
        path_str = ".".join(str(p) for p in first.absolute_path) or "<root>"
        raise ValueError(f"规划输出不符合 Schema（{path_str}: {first.message}）")

    # Shallow/deep copy via json roundtrip so caller input is not unexpectedly mutated
    result: dict[str, Any] = json.loads(json.dumps(raw_result, ensure_ascii=False))
    diagnosis = result["diagnosis"]
    photo_quality = diagnosis["photo_quality"]

    if photo_quality == "unusable":
        if result["plans"] or result["recommended_plan_id"] is not None or result["recommendation_reason"] is not None:
            raise ValueError("不可用照片不得输出改造方案或主推 ID")
        if not diagnosis.get("limitations"):
            raise ValueError("不可用照片必须提供至少一条限制说明")
        return result

    obs_ids: list[str] = [obs["id"] for obs in diagnosis.get("observations") or []]
    if len(obs_ids) != len(set(obs_ids)):
        raise ValueError("diagnosis.observations 存在重复的观察 ID")
    valid_obs_set = set(obs_ids)

    plans = result["plans"]
    if len(plans) != 3 or {p["plan_id"] for p in plans} != set(PLAN_IDS):
        raise ValueError("plans 必须恰好包含 daily、advance、breakthrough 三个不重复方案")

    # Sort deterministically regardless of array order returned by VLM
    plans.sort(key=lambda p: PLAN_IDS.index(p["plan_id"]))

    if result["recommended_plan_id"] not in PLAN_IDS:
        raise ValueError("recommended_plan_id 必须是有效的方案 ID")

    wears_glasses = diagnosis["wears_glasses"]
    actual_length = diagnosis["hair_length"]
    seen_combos: set[tuple[str, str, str]] = set()

    for plan in plans:
        for ref_id in plan["addresses"]:
            if ref_id not in valid_obs_set:
                raise ValueError(f"方案 {plan['plan_id']} 引用了不存在的观察 ID: {ref_id}")

        comps = plan["components"]
        hair_id = comps["hairstyle"]
        eye_id = comps["eyewear"]
        outfit_id = comps["outfit"]

        if hair_id not in catalog_index["hairstyles"]:
            raise ValueError(f"方案 {plan['plan_id']} 使用了不存在的发型 ID: {hair_id}")
        if eye_id not in catalog_index["eyewear"]:
            raise ValueError(f"方案 {plan['plan_id']} 使用了不存在的镜框 ID: {eye_id}")
        if outfit_id not in catalog_index["outfits"]:
            raise ValueError(f"方案 {plan['plan_id']} 使用了不存在的上衣 ID: {outfit_id}")

        if wears_glasses == "no" and eye_id == "keep_original":
            raise ValueError(f"原图未佩戴眼镜时，方案 {plan['plan_id']} 不得选择 keep_original")

        combo = (hair_id, eye_id, outfit_id)
        if combo in seen_combos:
            raise ValueError(f"方案 {plan['plan_id']} 与其他方案组件组合完全重复")
        seen_combos.add(combo)

        steps = plan["action_steps"]
        expected_orders = list(range(1, len(steps) + 1))
        if [step["order"] for step in steps] != expected_orders:
            raise ValueError(f"方案 {plan['plan_id']} 的 action_steps.order 必须从 1 开始连续递增")

        # Deterministic hair length feasibility enforcement
        hair_item = catalog_index["hairstyles"][hair_id]
        min_req_length = str((hair_item.get("requirements") or {}).get("minimum_hair_length") or "")
        feasibility = plan["feasibility"]
        if actual_length == "unknown":
            if feasibility["status"] == "ready_now":
                feasibility["status"] = "needs_confirmation"
                if "确认" not in feasibility["note"]:
                    feasibility["note"] = ("当前照片难以准确判断发长，建议现场与理发师确认。" + feasibility["note"])[:180]
        elif actual_length in HAIR_LENGTH_ORDER and min_req_length in HAIR_LENGTH_ORDER:
            if HAIR_LENGTH_ORDER[actual_length] < HAIR_LENGTH_ORDER[min_req_length]:
                if feasibility["status"] != "needs_growth":
                    feasibility["status"] = "needs_growth"
                    feasibility["note"] = (
                        f"当前可见发长偏短，该发型建议先留长至合适长度后再修剪，目前仅作后续造型方向参考。"
                    )

    return result


def build_v2_mock_plan(goal: str) -> dict[str, Any]:
    """Deterministic schema-compliant v2 mock plan using real catalog IDs."""
    recommended = {
        "clean": "daily",
        "mature": "advance",
        "breakthrough": "breakthrough",
        "discover": "advance",
    }.get(goal, "advance")
    rec_reason = {
        "clean": "结合你追求清爽好打理的目标，优先推荐低维护、立刻可落地的自然纹理短碎发。",
        "mature": "结合成熟气质诉求，优先推荐兼顾轮廓秩序感与日常亲和力的纹理三七侧分搭配针织 Polo。",
        "breakthrough": "结合你想要明显改变形象的目标，优先推荐辨识度更高的立体纹理前翘搭配炭灰挺括短夹克。",
        "discover": "综合你当前的发长条件与改造潜力，优先推荐在日常与通勤间平衡度最高的气质进阶方向。",
    }.get(goal, "综合当前造型状态与改造诉求，优先推荐完成度更高的气质进阶方案。")

    return {
        "diagnosis": {
            "summary": "当前基础五官与发长具备不错的整理空间，调整顶部层次、镜框视觉重量与近脸领型即可拉开明显清爽度。",
            "photo_quality": "limited",
            "limitations": ["当前为本地离线模拟规划结果，未调用外部视觉模型。"],
            "wears_glasses": "no",
            "hair_length": "medium",
            "hair_texture": "straight",
            "hair_density": "medium",
            "observations": [
                {
                    "id": "obs_1",
                    "observation": "当前顶部与前区轮廓略显平顺，缺少清晰的层次起伏。",
                    "opportunity": "通过轻碎层次或自然侧分建立发流方向，可提升整体精神感。",
                },
                {
                    "id": "obs_2",
                    "observation": "近脸领口线条偏柔和，整体风格辨识度尚未完全打开。",
                    "opportunity": "替换为利落的纯色质感领型或轻结构外套，可强化头肩利落感。",
                },
            ],
            "strengths": [
                "当前可见发长充足，适合探索多种短中发层次结构。",
                "原生发色与自然眉眼对比清晰，适合低饱和极简配色。",
            ],
        },
        "recommended_plan_id": recommended,
        "recommendation_reason": rec_reason,
        "plans": [
            {
                "plan_id": "daily",
                "name": "清爽日常",
                "design_intent": "减少顶部堆积感，保留自然亲和力并压低日常打理门槛。",
                "visual_intent": "fresh, clean and effortless",
                "addresses": ["obs_1"],
                "components": {
                    "hairstyle": "textured_crop",
                    "eyewear": "none",
                    "outfit": "clean_white_crew_neck",
                },
                "reason": "以自然纹理短碎发理顺顶部层次，保留清爽无镜框露眉眼状态，配合领口平整的暖白重磅圆领，改动轻、容错高。",
                "keywords": ["清爽", "低维护", "自然"],
                "feasibility": {
                    "status": "ready_now",
                    "note": "预计可直接尝试，建议到店与理发师确认前区发流方向。",
                },
                "barber_card": {
                    "title": "自然纹理短碎发",
                    "top": "顶部保留轻碎短层次与自然分离感，避免厚重盖头。",
                    "sides": "两侧自然收短过渡，贴合耳周轮廓不留厚堆积。",
                    "fringe": "保留轻薄不规则短碎刘海，避免一刀切齐刘海。",
                    "back": "后区根据实际头型干净收整，现场与理发师确认衔接。",
                    "styling": "顺发流吹干后取少量哑光发泥抓出顶部纹理即可。",
                    "confirm": ["确认前区自然发流方向", "确认两侧收短接受度"],
                },
                "action_steps": [
                    {"order": 1, "action": "优先到理发店修出顶部轻碎层次并清理两侧堆积。", "budget_band": "low"},
                    {"order": 2, "action": "换穿领口紧实不松垮的暖白重磅纯色圆领 T 恤。", "budget_band": "low"},
                ],
            },
            {
                "plan_id": "advance",
                "name": "轻熟质感",
                "design_intent": "通过不对称侧分与半结构领型拉高整体秩序感与完成度。",
                "visual_intent": "refined, mature and composed",
                "addresses": ["obs_1", "obs_2"],
                "components": {
                    "hairstyle": "textured_side_swept",
                    "eyewear": "thin_titanium",
                    "outfit": "navy_knit_polo",
                },
                "reason": "用纹理三七侧分适度露额提升轻熟气场，搭配枪灰轻量钛框与藏青针织 Polo，兼顾日常通勤与约会质感。",
                "keywords": ["轻熟", "利落", "通勤"],
                "feasibility": {
                    "status": "needs_confirmation",
                    "note": "需理发师现场确认自然分线方向与发根支撑力。",
                },
                "barber_card": {
                    "title": "纹理三七侧分",
                    "top": "顶部保留中短层次，方便斜向吹出自然不对称发流。",
                    "sides": "两侧适度收短干净，不做生硬高断层。",
                    "fringe": "前区按自然分线斜分，适度露出部分额头。",
                    "back": "后区保持干净利落的自然层次衔接，现场确认头型。",
                    "styling": "按分线吹抬发根，用少量轻质哑光发蜡定型。",
                    "confirm": ["确认自然分线与发旋位置", "确认日常是否愿意简单吹整"],
                },
                "action_steps": [
                    {"order": 1, "action": "修剪三七侧分层次并学习 2 分钟吹风定分线手法。", "budget_band": "low"},
                    {"order": 2, "action": "添置一件领型挺括的深藏青细针织 Polo。", "budget_band": "medium"},
                    {"order": 3, "action": "按需试戴枪灰细钛框作为知性风格点缀。", "budget_band": "medium"},
                ],
            },
            {
                "plan_id": "breakthrough",
                "name": "先锋廓形",
                "design_intent": "放大前区立体轮廓与硬朗外套线条，制造显著风格反差。",
                "visual_intent": "distinctive, structured and confident",
                "addresses": ["obs_1", "obs_2"],
                "components": {
                    "hairstyle": "textured_quiff",
                    "eyewear": "structured_dark_acetate",
                    "outfit": "charcoal_structured_jacket",
                },
                "reason": "前区立体纹理前翘彻底打破平顺日常印象，配合深色窄矩形板材框与炭灰挺括短夹克，形成极强辨识度。",
                "keywords": ["突破", "立体", "辨识度"],
                "feasibility": {
                    "status": "needs_confirmation",
                    "note": "前翘结构对发根支撑力与日常打理有一定要求，建议现场确认发质。",
                },
                "barber_card": {
                    "title": "立体纹理前翘",
                    "top": "前区保留足够层次长度以形成向上向后的纹理结构。",
                    "sides": "两侧紧凑收短，突出前顶部的集中视觉焦点。",
                    "fringe": "前区整体向上向后吹整，保持发丝分离不僵硬。",
                    "back": "后区体积自然递减贴合头型，由理发师现场把控。",
                    "styling": "吹风逆发流定型后配合强支撑哑光发泥与少量定型喷雾。",
                    "confirm": ["确认前区发质支撑力", "确认能否接受每日吹整打理"],
                },
                "action_steps": [
                    {"order": 1, "action": "按立体前翘结构修剪并请理发师示范吹整手法。", "budget_band": "low"},
                    {"order": 2, "action": "准备一件合肩挺括的炭灰短夹克搭配深色内搭。", "budget_band": "medium"},
                    {"order": 3, "action": "试戴深炭色窄矩形板材框强化整体先锋线条。", "budget_band": "medium"},
                ],
            },
        ],
    }


async def _call_chat_completion_json(
    *,
    client: httpx.AsyncClient,
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, Any]],
    timeout_seconds: float,
    json_mode: str = "json_object",
    schema_dict: Optional[dict[str, Any]] = None,
    max_tokens: int = 3500,
) -> tuple[dict[str, Any], Optional[dict[str, Any]], int]:
    cleaned_base = base_url.rstrip("/")
    if not cleaned_base.startswith(("http://", "https://")):
        raise ValueError("视觉模型接口地址缺少 http/https 协议前缀")

    payload: dict[str, Any] = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    if json_mode == "json_object":
        payload["response_format"] = {"type": "json_object"}
    elif json_mode == "json_schema" and schema_dict is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "style_ai_v2_plan",
                "strict": False,
                "schema": schema_dict,
            },
        }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    t0 = time.monotonic()
    resp = await client.post(
        f"{cleaned_base}/chat/completions",
        headers=headers,
        json=payload,
        timeout=httpx.Timeout(timeout_seconds, connect=15.0),
    )
    resp.raise_for_status()
    elapsed_ms = int((time.monotonic() - t0) * 1000)

    body = resp.json()
    choices = body.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        raise ValueError("视觉模型响应缺少 choices 字段")
    content = (choices[0].get("message") or {}).get("content")
    if isinstance(content, list):
        text_parts = [str(blk.get("text") or "") for blk in content if isinstance(blk, dict) and blk.get("type") == "text"]
        raw_text = "\n".join(text_parts)
    else:
        raw_text = str(content or "")
    parsed = parse_llm_json(raw_text)
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else None
    return parsed, usage, elapsed_ms


async def call_v2_planner(
    *,
    image_path: Path,
    goal: str,
    config: V2Config,
    client: httpx.AsyncClient,
    raw_catalog: dict[str, Any],
    catalog_index: dict[str, dict[str, dict[str, Any]]],
    schema_path: Path = DEFAULT_V2_SCHEMA_PATH,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Single-call VLM diagnosis + 3-plan planning, with at most one photo-retaining repair call."""
    traces: list[dict[str, Any]] = []
    if config.mock_vision:
        await asyncio.sleep(0.05)
        mock_plan = validate_and_normalize_v2_plan(build_v2_mock_plan(goal), catalog_index, schema_path=schema_path)
        traces.append(
            {
                "phase": "planner",
                "model_id": "mock_v2",
                "attempt": 1,
                "elapsed_ms": 50,
                "outcome": "ok",
                "error_code": None,
                "usage": None,
                "cost": None,
            }
        )
        return mock_plan, traces

    schema_dict, _ = load_v2_schema(schema_path)
    projected_catalog = project_catalog_for_planner(raw_catalog)
    user_text = V2_PLANNER_USER_TEMPLATE.format(
        goal_id=goal,
        goal_label=V2_GOALS.get(goal, V2_GOALS["discover"]),
        catalog_json=json.dumps(projected_catalog, ensure_ascii=False),
        plan_schema_json=json.dumps(schema_dict, ensure_ascii=False),
    )
    photo_uri = _image_to_data_uri(image_path, mime="image/jpeg")

    base_messages: list[dict[str, Any]] = [
        {"role": "system", "content": V2_PLANNER_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": user_text},
                {"type": "image_url", "image_url": {"url": photo_uri}},
            ],
        },
    ]

    last_error: Optional[Exception] = None
    last_raw: Optional[dict[str, Any]] = None
    for attempt in (1, 2):
        messages = list(base_messages)
        if attempt == 2 and last_error is not None:
            prev_summary = json.dumps(last_raw, ensure_ascii=False)[:1800] if last_raw is not None else "{}"
            messages.append({"role": "assistant", "content": prev_summary})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"上一份 JSON 未通过严格校验，错误原因：{last_error}。\n"
                        "请结合原始照片重新输出一个完全符合 Schema 与组件库约束的单个合法 JSON 对象，不要附加任何解释或 Markdown。"
                    ),
                }
            )
        try:
            raw_json, usage, elapsed_ms = await _call_chat_completion_json(
                client=client,
                base_url=config.vision_base_url,
                api_key=config.vision_api_key,
                model=config.vision_model,
                messages=messages,
                timeout_seconds=config.vision_timeout_seconds,
                json_mode=config.vision_json_mode,
                schema_dict=schema_dict,
            )
            last_raw = raw_json
            validated = validate_and_normalize_v2_plan(raw_json, catalog_index, schema_path=schema_path)
            traces.append(
                {
                    "phase": "planner",
                    "model_id": config.vision_model,
                    "attempt": attempt,
                    "elapsed_ms": elapsed_ms,
                    "outcome": "ok",
                    "error_code": None,
                    "usage": usage,
                    "cost": _extract_usage_cost(usage),
                }
            )
            return validated, traces
        except Exception as exc:
            last_error = exc
            traces.append(
                {
                    "phase": "planner",
                    "model_id": config.vision_model,
                    "attempt": attempt,
                    "elapsed_ms": 0,
                    "outcome": "error",
                    "error_code": type(exc).__name__,
                    "usage": None,
                    "cost": None,
                }
            )
            if isinstance(exc, (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError)):
                break

    assert last_error is not None
    raise last_error


def _extract_usage_cost(usage: Any) -> Optional[float]:
    if not isinstance(usage, dict):
        return None
    for key in ("cost", "total_cost", "cost_usd"):
        val = usage.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
    return None


def validate_qc_response(raw: Any) -> tuple[str, Optional[str]]:
    """Return (quality_status, reject_reason_or_none) strictly per deterministic QC matrix."""
    if not isinstance(raw, dict):
        return "unavailable", None
    decision = str(raw.get("decision") or "").strip().lower()
    reason = str(raw.get("reason") or "").strip().lower()
    if decision == "pass" and reason == "none":
        return "passed", None
    if decision == "reject" and reason in QC_DEFECT_REASONS:
        return "rejected", reason
    if decision == "uncertain" and reason == "insufficient_evidence":
        return "unavailable", None
    return "unavailable", None


async def run_single_image_qc(
    *,
    original_image: Path,
    staged_image: Path,
    expected_eyewear: str,
    config: V2Config,
    client: httpx.AsyncClient,
) -> tuple[str, Optional[str], int]:
    """Run conservative single-image defect QC. Timeout/error degrades to 'unavailable'."""
    if not config.qc_enabled:
        return "disabled", None, 0
    if config.mock_vision:
        return "passed", None, 5

    orig_uri = _image_to_data_uri(original_image, mime="image/jpeg")
    gen_uri = _image_to_data_uri(staged_image, mime="image/png")
    user_text = (
        "Inspect these two images in order:\n\n"
        "Image 1: original reference portrait.\n"
        "Image 2: generated styling result.\n\n"
        f"Expected final eyewear state:\n{expected_eyewear}\n\n"
        "Check only obvious identity changes and severe rendering defects.\n"
        "Return the required JSON object."
    )
    messages = [
        {"role": "system", "content": QC_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": user_text},
                {"type": "image_url", "image_url": {"url": orig_uri}},
                {"type": "image_url", "image_url": {"url": gen_uri}},
            ],
        },
    ]

    t0 = time.monotonic()
    try:
        raw_qc, _, elapsed_ms = await _call_chat_completion_json(
            client=client,
            base_url=config.qc_base_url,
            api_key=config.qc_api_key,
            model=config.qc_model,
            messages=messages,
            timeout_seconds=config.qc_timeout_seconds,
            json_mode="json_object",
            max_tokens=200,
        )
        status, reason = validate_qc_response(raw_qc)
        return status, reason, elapsed_ms
    except Exception:
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        return "unavailable", None, elapsed_ms


def project_v2_public_job(job: dict[str, Any]) -> dict[str, Any]:
    """Return strict public API representation without token hashes, prompts, or secrets."""
    return {
        "id": job.get("id"),
        "pipeline_version": "v2",
        "status": job.get("status"),
        "stage": job.get("stage"),
        "progress": int(job.get("progress") or 0),
        "goal": job.get("goal"),
        "cohort": job.get("cohort", "unknown"),
        "created_at": job.get("created_at"),
        "completed_at": job.get("completed_at"),
        "expires_at": job.get("expires_at"),
        "error": job.get("error"),
        "is_mock": bool(job.get("is_mock", False)),
        "original_image_url": job.get("original_image_url"),
        "diagnosis": job.get("diagnosis"),
        "recommended_plan_id": job.get("recommended_plan_id"),
        "recommendation_reason": job.get("recommendation_reason"),
        "plans": job.get("plans") or [],
    }


def _update_plan_patch(
    store: JobStore,
    job_id: str,
    plan_id: str,
    patch: dict[str, Any],
) -> Optional[dict[str, Any]]:
    """Safely patch a single plan inside per-job lock, guarding illegal transitions."""

    def _mutate(job: dict[str, Any]) -> None:
        if job.get("status") != "processing":
            return
        target = next(
            (p for p in (job.get("plans") or []) if isinstance(p, dict) and p.get("plan_id") == plan_id),
            None,
        )
        if target is None:
            return
        if target.get("image_status") in {"ready", "cancelled"}:
            return
        target.update(patch)
        job["progress"] = compute_v2_progress(job)

    updated = store.update_job(job_id, _mutate)
    if updated is None or updated.get("status") != "processing":
        return None
    return updated


async def process_v2_job(
    *,
    job_id: str,
    image_path: Path,
    goal: str,
    store: JobStore,
    client: httpx.AsyncClient,
    config: V2Config,
    image_semaphore: asyncio.Semaphore,
    planner_fn: Optional[Callable[..., Any]] = None,
    image_fn: Optional[Callable[..., Any]] = None,
    qc_fn: Optional[Callable[..., Any]] = None,
    catalog_path: Path = DEFAULT_MALE_CATALOG_PATH,
    schema_path: Path = DEFAULT_V2_SCHEMA_PATH,
) -> None:
    """Execute the full v2 pipeline with progressive persistence, parallel gen, QC, and cleanup."""
    active_planner = planner_fn or call_v2_planner
    active_image_gen = image_fn or generate_image
    active_qc = qc_fn or run_single_image_qc

    def _append_trace(record: dict[str, Any]) -> None:
        enriched = {
            "timestamp": int(time.time()),
            "job_id": job_id,
            "pipeline_version": "v2",
            "catalog_digest": config.catalog_digest,
            **record,
        }
        store.append_trace(job_id, enriched)

    async def _run_body() -> None:
        raw_catalog, catalog_index, _ = get_male_catalog(catalog_path)

        # 1. Mark analyzing
        started = store.update_job(
            job_id,
            lambda j: j.update(status="processing", stage="analyzing", progress=max(int(j.get("progress") or 0), 15))
            if j.get("status") in {"queued", "processing"}
            else None,
        )
        if started is None or started.get("status") != "processing":
            return

        # 2. Single-call VLM diagnosis + 3-plan planning
        plan_result, planner_traces = await active_planner(
            image_path=image_path,
            goal=goal,
            config=config,
            client=client,
            raw_catalog=raw_catalog,
            catalog_index=catalog_index,
            schema_path=schema_path,
        )
        for tr in planner_traces:
            _append_trace(tr)

        # Always re-validate even if planner_fn was injected in tests
        plan_result = validate_and_normalize_v2_plan(plan_result, catalog_index, schema_path=schema_path)
        diagnosis = plan_result["diagnosis"]

        # 3. Unusable photo fast terminal exit
        if diagnosis["photo_quality"] == "unusable":
            now = int(time.time())
            reason_msg = str((diagnosis.get("limitations") or ["照片不符合分析条件，请重新上传单人正面照。"])[0]).strip()[:180]
            store.update_job(
                job_id,
                lambda j: j.update(
                    status="failed",
                    stage="photo_unusable",
                    progress=100,
                    diagnosis=diagnosis,
                    recommended_plan_id=None,
                    recommendation_reason=None,
                    plans=[],
                    error=reason_msg,
                    completed_at=now,
                    expires_at=int(now + config.retention_hours * 3600),
                )
                if j.get("status") == "processing"
                else None,
            )
            store.clear_staging(job_id)
            return

        # 4. Expand runtime fields + component_details and persist immediately for progressive polling
        initial_plans: list[dict[str, Any]] = []
        for plan in plan_result["plans"]:
            enriched_plan = dict(plan)
            enriched_plan["component_details"] = build_component_details(plan, catalog_index)
            if config.image_gen_enabled:
                enriched_plan["image_status"] = "pending"
                enriched_plan["quality_status"] = "pending" if config.qc_enabled else "disabled"
            else:
                enriched_plan["image_status"] = "skipped"
                enriched_plan["quality_status"] = "disabled"
            enriched_plan["image_url"] = None
            enriched_plan["image_note"] = None
            enriched_plan["attempts"] = 0
            initial_plans.append(enriched_plan)

        persisted = store.update_job(
            job_id,
            lambda j: j.update(
                stage="generating_images" if config.image_gen_enabled else "ready",
                progress=40 if config.image_gen_enabled else 100,
                diagnosis=diagnosis,
                recommended_plan_id=plan_result["recommended_plan_id"],
                recommendation_reason=plan_result["recommendation_reason"],
                plans=initial_plans,
                is_mock=config.mock_vision,
            )
            if j.get("status") == "processing"
            else None,
        )
        if persisted is None or persisted.get("status") != "processing":
            return

        # 5. Skip image generation cleanly when disabled (internal debug mode)
        if not config.image_gen_enabled:
            now = int(time.time())
            store.update_job(
                job_id,
                lambda j: j.update(
                    status="completed",
                    stage="ready",
                    progress=100,
                    completed_at=now,
                    expires_at=int(now + config.retention_hours * 3600),
                )
                if j.get("status") == "processing"
                else None,
            )
            return

        # 6. Independent concurrent generation for the 3 plans
        plan_by_id = {p["plan_id"]: p for p in plan_result["plans"]}

        async def _generate_one_plan(plan_id: str) -> None:
            plan_spec = plan_by_id[plan_id]
            eyewear_id = plan_spec["components"]["eyewear"]
            expected_eye = expected_qc_eyewear_state(diagnosis.get("wears_glasses", "unknown"), eyewear_id)
            retry_reason: Optional[str] = None
            attempts = 0
            max_attempts = 2

            while attempts < max_attempts:
                attempts += 1
                status_label = "generating" if attempts == 1 else "retrying"
                if _update_plan_patch(store, job_id, plan_id, {"image_status": status_label, "attempts": attempts}) is None:
                    return

                prompt = build_image_prompt(diagnosis, plan_spec, catalog_index, retry_reason=retry_reason)
                prompt_digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
                staged_path = store.staging_image_path(job_id, plan_id, attempts)

                try:
                    async with image_semaphore:
                        # Double-check task not cancelled/deleted right after acquiring semaphore
                        snap = store.update_job(job_id, lambda _j: None)
                        if snap is None or snap.get("status") != "processing":
                            staged_path.unlink(missing_ok=True)
                            return
                        gen = await active_image_gen(client, config.image_config, image_path, prompt)

                    staged_path.parent.mkdir(parents=True, exist_ok=True)
                    staged_path.write_bytes(gen.data)

                    # Move to checking
                    if _update_plan_patch(store, job_id, plan_id, {"image_status": "checking"}) is None:
                        staged_path.unlink(missing_ok=True)
                        return

                    qc_status, qc_reject_reason, qc_elapsed_ms = await active_qc(
                        original_image=image_path,
                        staged_image=staged_path,
                        expected_eyewear=expected_eye,
                        config=config,
                        client=client,
                    )

                    trace_item: dict[str, Any] = {
                        "phase": "image_gen",
                        "plan_id": plan_id,
                        "model_id": gen.model,
                        "protocol": gen.protocol,
                        "prompt_digest": prompt_digest,
                        "attempt": attempts,
                        "elapsed_ms": gen.elapsed_ms,
                        "qc_elapsed_ms": qc_elapsed_ms,
                        "qc_status": qc_status,
                        "outcome": "published" if qc_status in {"passed", "disabled", "unavailable"} else "qc_rejected",
                        "error_code": qc_reject_reason,
                        "usage": gen.usage,
                        "cost": gen.cost,
                    }
                    if config.trace_prompts:
                        trace_item["prompt_text"] = prompt
                    _append_trace(trace_item)

                    if qc_status == "rejected":
                        staged_path.unlink(missing_ok=True)
                        retry_reason = qc_reject_reason or "severe_artifact"
                        if attempts < max_attempts:
                            continue
                        _update_plan_patch(
                            store,
                            job_id,
                            plan_id,
                            {
                                "image_status": "failed",
                                "quality_status": "rejected",
                                "image_note": "生成效果未通过一致性检查，已跳过该张效果图。",
                                "attempts": attempts,
                            },
                        )
                        return

                    # Publish atomically (passed / disabled / unavailable)
                    image_url = f"/api/jobs/{job_id}/assets/{plan_id}.png"
                    published = store.publish_staged_image(
                        job_id,
                        plan_id,
                        staged_path,
                        image_url=image_url,
                        patch={
                            "image_status": "ready",
                            "quality_status": qc_status,
                            "image_note": None,
                            "attempts": attempts,
                        },
                    )
                    if published is None:
                        staged_path.unlink(missing_ok=True)
                    return

                except asyncio.CancelledError:
                    staged_path.unlink(missing_ok=True)
                    raise
                except ImageProviderError as exc:
                    staged_path.unlink(missing_ok=True)
                    _append_trace(
                        {
                            "phase": "image_gen",
                            "plan_id": plan_id,
                            "model_id": config.image_config.model,
                            "protocol": config.image_config.protocol,
                            "prompt_digest": prompt_digest,
                            "attempt": attempts,
                            "elapsed_ms": 0,
                            "outcome": "error",
                            "error_code": exc.error_code,
                            "usage": None,
                            "cost": None,
                        }
                    )
                    if exc.retryable and attempts < max_attempts:
                        continue
                    _update_plan_patch(
                        store,
                        job_id,
                        plan_id,
                        {
                            "image_status": "failed",
                            "quality_status": "unavailable" if config.qc_enabled else "disabled",
                            "image_note": sanitize_v2_error(exc),
                            "attempts": attempts,
                        },
                    )
                    return
                except Exception as exc:
                    staged_path.unlink(missing_ok=True)
                    _append_trace(
                        {
                            "phase": "image_gen",
                            "plan_id": plan_id,
                            "model_id": config.image_config.model,
                            "protocol": config.image_config.protocol,
                            "prompt_digest": prompt_digest,
                            "attempt": attempts,
                            "elapsed_ms": 0,
                            "outcome": "error",
                            "error_code": type(exc).__name__,
                            "usage": None,
                            "cost": None,
                        }
                    )
                    _update_plan_patch(
                        store,
                        job_id,
                        plan_id,
                        {
                            "image_status": "failed",
                            "quality_status": "unavailable" if config.qc_enabled else "disabled",
                            "image_note": sanitize_v2_error(exc),
                            "attempts": attempts,
                        },
                    )
                    return

        await asyncio.gather(*(_generate_one_plan(pid) for pid in PLAN_IDS))

        # 7. Finalize job status from latest per-plan terminal states
        now = int(time.time())

        def _finalize(job: dict[str, Any]) -> None:
            if job.get("status") != "processing":
                return
            plans = job.get("plans") or []
            ready_count = sum(1 for p in plans if isinstance(p, dict) and p.get("image_status") == "ready")
            if ready_count == len(PLAN_IDS):
                job["status"] = "completed"
                job["stage"] = "ready"
                job["error"] = None
            elif ready_count > 0:
                job["status"] = "partial"
                job["stage"] = "ready"
                job["error"] = None
            else:
                job["status"] = "failed"
                job["stage"] = "error"
                job["error"] = "三套效果图均未生成成功，请保留诊断参考或稍后重试。"
            job["progress"] = 100
            job["completed_at"] = now
            job["expires_at"] = int(now + config.retention_hours * 3600)

        store.update_job(job_id, _finalize)
        store.clear_staging(job_id)

    try:
        await asyncio.wait_for(_run_body(), timeout=config.job_timeout_seconds)
    except asyncio.CancelledError:
        now = int(time.time())

        def _mark_cancelled(job: dict[str, Any]) -> None:
            if job.get("status") in {"completed", "partial", "failed"}:
                return
            job["status"] = "cancelled"
            job["stage"] = "cancelled"
            job["progress"] = 100
            job["error"] = "任务已取消"
            job["completed_at"] = now
            job["expires_at"] = int(now + config.retention_hours * 3600)
            for plan in job.get("plans") or []:
                if isinstance(plan, dict) and plan.get("image_status") not in PLAN_TERMINAL_STATUSES:
                    plan["image_status"] = "cancelled"

        store.update_job(job_id, _mark_cancelled)
        store.clear_staging(job_id)
        raise
    except asyncio.TimeoutError:
        now = int(time.time())

        def _mark_timeout(job: dict[str, Any]) -> None:
            if job.get("status") != "processing":
                return
            plans = job.get("plans") or []
            for plan in plans:
                if isinstance(plan, dict) and plan.get("image_status") not in PLAN_TERMINAL_STATUSES:
                    plan["image_status"] = "failed"
                    plan["image_note"] = "单任务总耗时已达上限，未完成该张生成。"
            ready_count = sum(1 for p in plans if isinstance(p, dict) and p.get("image_status") == "ready")
            if ready_count > 0:
                job["status"] = "partial"
                job["stage"] = "ready"
                job["error"] = None
            else:
                job["status"] = "failed"
                job["stage"] = "error"
                job["error"] = "分析或生图总耗时超时，请稍后重试。"
            job["progress"] = 100
            job["completed_at"] = now
            job["expires_at"] = int(now + config.retention_hours * 3600)

        store.update_job(job_id, _mark_timeout)
        store.clear_staging(job_id)
    except Exception as exc:
        now = int(time.time())
        clean_err = sanitize_v2_error(exc)

        def _mark_failed(job: dict[str, Any]) -> None:
            if job.get("status") in {"completed", "partial", "cancelled"}:
                return
            job["status"] = "failed"
            job["stage"] = "error"
            job["progress"] = 100
            job["error"] = clean_err
            job["completed_at"] = now
            job["expires_at"] = int(now + config.retention_hours * 3600)

        store.update_job(job_id, _mark_failed)
        store.clear_staging(job_id)


# ==================== 18-IMAGE BLIND BENCHMARK CLI ====================

async def run_benchmark(
    *,
    cases_path: Path,
    models: list[str],
    protocols: Optional[list[str]],
    output_dir: Path,
    config: Optional[V2Config] = None,
    planner_fn: Optional[Callable[..., Any]] = None,
    image_fn: Optional[Callable[..., Any]] = None,
    seed: Optional[int] = None,
) -> dict[str, Any]:
    """Run blinded comparison across models using identical planning results & prompts (no retries)."""
    cfg = config or load_v2_config()
    raw_catalog, catalog_index, catalog_digest = get_male_catalog()

    if len(models) < 2:
        raise ValueError("benchmark 至少需要指定 2 个候选模型")
    resolved_protocols = list(protocols) if protocols else [cfg.image_config.protocol] * len(models)
    if len(resolved_protocols) == 1:
        resolved_protocols = resolved_protocols * len(models)
    if len(resolved_protocols) != len(models):
        raise ValueError("--protocols 数量必须与 --models 一致或仅传 1 个")

    cases_raw = json.loads(cases_path.read_text(encoding="utf-8"))
    cases = cases_raw.get("cases") if isinstance(cases_raw, dict) else cases_raw
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases.json 必须包含非空 cases 数组")

    output_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed if seed is not None else int(time.time()))
    active_planner = planner_fn or call_v2_planner
    active_image = image_fn or generate_image

    blinded_manifest: dict[str, Any] = {
        "catalog_digest": catalog_digest,
        "created_at": int(time.time()),
        "cases": [],
    }
    private_mapping: dict[str, Any] = {
        "models": [{"index": idx, "model": m, "protocol": p} for idx, (m, p) in enumerate(zip(models, resolved_protocols))],
        "case_mappings": {},
    }
    metrics_lines: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=httpx.Timeout(cfg.image_config.timeout_seconds, connect=15.0)) as client:
        for case in cases:
            case_id = str(case["id"]).strip()
            photo_path = (cases_path.parent / str(case["photo"])).resolve()
            goal = str(case.get("goal") or "discover").strip()
            if goal not in V2_GOALS:
                goal = "discover"
            if not photo_path.exists():
                raise FileNotFoundError(f"测试照片不存在: {photo_path}")

            case_dir = output_dir / case_id
            case_dir.mkdir(parents=True, exist_ok=True)

            plan_result, _ = await active_planner(
                image_path=photo_path,
                goal=goal,
                config=cfg,
                client=client,
                raw_catalog=raw_catalog,
                catalog_index=catalog_index,
            )
            plan_result = validate_and_normalize_v2_plan(plan_result, catalog_index)
            (case_dir / "plan.json").write_text(json.dumps(plan_result, ensure_ascii=False, indent=2), encoding="utf-8")

            diagnosis = plan_result["diagnosis"]
            if diagnosis["photo_quality"] == "unusable":
                blinded_manifest["cases"].append({"id": case_id, "goal": goal, "status": "photo_unusable", "plans": []})
                continue

            # Randomize candidate labels per case for blinding
            labels = [chr(ord("A") + i) for i in range(len(models))]
            shuffled_indices = list(range(len(models)))
            rng.shuffle(shuffled_indices)
            label_to_model = {
                labels[pos]: {"model": models[m_idx], "protocol": resolved_protocols[m_idx]}
                for pos, m_idx in enumerate(shuffled_indices)
            }
            private_mapping["case_mappings"][case_id] = label_to_model

            case_plan_entries: list[dict[str, Any]] = []
            for plan in plan_result["plans"]:
                plan_id = plan["plan_id"]
                prompt = build_image_prompt(diagnosis, plan, catalog_index, retry_reason=None)
                prompt_digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
                variants: list[dict[str, Any]] = []

                for label in labels:
                    target_spec = label_to_model[label]
                    model_id = target_spec["model"]
                    protocol = target_spec["protocol"]
                    model_img_cfg = ImageConfig(
                        base_url=cfg.image_config.base_url,
                        api_key=cfg.image_config.api_key,
                        model=model_id,
                        protocol=protocol,
                        size=cfg.image_config.size,
                        quality=cfg.image_config.quality,
                        timeout_seconds=cfg.image_config.timeout_seconds,
                        max_output_bytes=cfg.image_config.max_output_bytes,
                        allowed_download_hosts=cfg.image_config.allowed_download_hosts,
                    )
                    out_file = case_dir / f"{plan_id}_candidate_{label}.png"
                    t0 = time.monotonic()
                    try:
                        gen = await active_image(client, model_img_cfg, photo_path, prompt)
                        out_file.write_bytes(gen.data)
                        variants.append(
                            {
                                "candidate": label,
                                "status": "ok",
                                "file": str(out_file.relative_to(output_dir)),
                            }
                        )
                        metrics_lines.append(
                            {
                                "case_id": case_id,
                                "plan_id": plan_id,
                                "candidate": label,
                                "model": model_id,
                                "protocol": protocol,
                                "prompt_digest": prompt_digest,
                                "status": "ok",
                                "elapsed_ms": gen.elapsed_ms,
                                "usage": gen.usage,
                                "cost": gen.cost,
                                "error": None,
                            }
                        )
                    except Exception as exc:
                        elapsed_ms = int((time.monotonic() - t0) * 1000)
                        clean_err = sanitize_v2_error(exc)
                        variants.append({"candidate": label, "status": "failed", "file": None, "error": clean_err})
                        metrics_lines.append(
                            {
                                "case_id": case_id,
                                "plan_id": plan_id,
                                "candidate": label,
                                "model": model_id,
                                "protocol": protocol,
                                "prompt_digest": prompt_digest,
                                "status": "failed",
                                "elapsed_ms": elapsed_ms,
                                "usage": None,
                                "cost": None,
                                "error": clean_err,
                            }
                        )

                case_plan_entries.append(
                    {
                        "plan_id": plan_id,
                        "name": plan["name"],
                        "components": plan["components"],
                        "prompt_digest": prompt_digest,
                        "candidates": variants,
                    }
                )

            blinded_manifest["cases"].append(
                {
                    "id": case_id,
                    "goal": goal,
                    "status": "ok",
                    "plans": case_plan_entries,
                }
            )

    (output_dir / "blinded_manifest.json").write_text(
        json.dumps(blinded_manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "private_model_mapping.json").write_text(
        json.dumps(private_mapping, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    with (output_dir / "metrics.jsonl").open("w", encoding="utf-8") as fh:
        for row in metrics_lines:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "output_dir": str(output_dir),
        "total_calls": len(metrics_lines),
        "succeeded": sum(1 for r in metrics_lines if r["status"] == "ok"),
        "failed": sum(1 for r in metrics_lines if r["status"] != "ok"),
    }


def _build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Style AI v2 pipeline utilities")
    sub = parser.add_subparsers(dest="command", required=True)

    bench = sub.add_parser("benchmark", help="Run blinded model comparison (e.g. 3 cases x 3 plans x 2 models = 18 images)")
    bench.add_argument("--cases", required=True, help="Path to cases.json")
    bench.add_argument("--models", nargs="+", required=True, help="Two or more candidate image model IDs")
    bench.add_argument("--protocols", nargs="+", default=None, help="Optional protocol per model (images_edits | chat_image)")
    bench.add_argument("--output", required=True, help="Output directory (should be under gitignored backend/data/)")
    bench.add_argument("--seed", type=int, default=None, help="Optional random seed for blinding")
    return parser


def main_cli(argv: Optional[list[str]] = None) -> int:
    from dotenv import load_dotenv

    load_dotenv(ROOT_DIR / ".env")
    parser = _build_cli()
    args = parser.parse_args(argv)
    if args.command == "benchmark":
        summary = asyncio.run(
            run_benchmark(
                cases_path=Path(args.cases).resolve(),
                models=args.models,
                protocols=args.protocols,
                output_dir=Path(args.output).resolve(),
                seed=args.seed,
            )
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main_cli())
