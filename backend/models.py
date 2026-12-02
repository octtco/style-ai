from __future__ import annotations

import json
import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

FaceShape = Literal["oval", "round", "square", "oblong", "heart", "square_oval", "unknown"]
PresenceLevel = Literal["soft", "medium", "strong", "unknown"]
SubtlePresenceLevel = Literal["subtle", "medium", "strong", "unknown"]
VisualWeightLevel = Literal["low", "medium", "medium_high", "high", "unknown"]
LowMedHighLevel = Literal["low", "medium", "high", "unknown"]
HairTexture = Literal["straight", "straight_slight_wave", "wavy", "curly", "unknown"]
HairLength = Literal["short", "medium", "long", "unknown"]
PhotoAngle = Literal["front", "slight_turn", "side", "unknown"]
PlanPosition = Literal["most_suitable", "more_mature", "softer_relaxed", "exploration"]

FACE_SHAPES = {"oval", "round", "square", "oblong", "heart", "square_oval", "unknown"}
PRESENCE_LEVELS = {"soft", "medium", "strong", "unknown"}
SUBTLE_PRESENCE_LEVELS = {"subtle", "medium", "strong", "unknown"}
VISUAL_WEIGHT_LEVELS = {"low", "medium", "medium_high", "high", "unknown"}
LOW_MED_HIGH_LEVELS = {"low", "medium", "high", "unknown"}
HAIR_TEXTURES = {"straight", "straight_slight_wave", "wavy", "curly", "unknown"}
HAIR_LENGTHS = {"short", "medium", "long", "unknown"}
PHOTO_ANGLES = {"front", "slight_turn", "side", "unknown"}


class FaceProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shape: FaceShape = "unknown"
    jaw_presence: PresenceLevel = "unknown"
    cheekbone_presence: PresenceLevel = "unknown"


class FeaturesProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visual_weight: VisualWeightLevel = "unknown"
    contrast: LowMedHighLevel = "unknown"
    softness: LowMedHighLevel = "unknown"
    brow_presence: SubtlePresenceLevel = "unknown"
    eye_presence: SubtlePresenceLevel = "unknown"


class HairProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    density: LowMedHighLevel = "unknown"
    texture: HairTexture = "unknown"
    length: HairLength = "unknown"
    current_style: str = "未知"


class PhotoQuality(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lighting: str = "自然室内光"
    angle: PhotoAngle = "unknown"
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)


class StyleProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    face: FaceProfile
    features: FeaturesProfile
    hair: HairProfile
    photo_quality: PhotoQuality
    limitations: list[str] = Field(default_factory=list)


class PlanComponents(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hairstyle: str
    hair_color: str
    eyewear: str
    outfit: str


class StylePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    style_id: str
    name: str
    position: PlanPosition
    score: float = Field(ge=0.0, le=1.0)
    components: PlanComponents
    keywords: list[str] = Field(min_length=2)
    reason: str
    image_url: Optional[str] = None
    image_note: Optional[str] = None

    def to_schema_dict(self) -> dict[str, Any]:
        payload = self.model_dump()
        if payload.get("image_note") is None:
            payload.pop("image_note", None)
        return payload


_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def parse_llm_json(raw_text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from LLM text, tolerating markdown fences."""
    cleaned = _FENCE_RE.sub("", (raw_text or "").strip()).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("视觉模型未返回有效的 JSON 对象")
        parsed = json.loads(cleaned[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("视觉模型返回的数据结构不是 JSON 对象")
    return parsed


def _coerce_enum(value: Any, allowed: set[str], aliases: Optional[dict[str, str]] = None) -> str:
    if not isinstance(value, str):
        return "unknown"
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    if aliases and normalized in aliases:
        normalized = aliases[normalized]
    return normalized if normalized in allowed else "unknown"


def normalize_profile(raw: dict[str, Any]) -> StyleProfile:
    """Coerce raw vision LLM JSON into a strictly schema-compliant StyleProfile."""
    face_raw = raw.get("face") if isinstance(raw.get("face"), dict) else {}
    feat_raw = raw.get("features") if isinstance(raw.get("features"), dict) else {}
    hair_raw = raw.get("hair") if isinstance(raw.get("hair"), dict) else {}
    pq_raw = raw.get("photo_quality") if isinstance(raw.get("photo_quality"), dict) else {}

    conf_raw = pq_raw.get("confidence", 0.75)
    try:
        confidence = max(0.0, min(1.0, round(float(conf_raw), 2)))
    except (TypeError, ValueError):
        confidence = 0.75

    lims_raw = raw.get("limitations")
    limitations: list[str] = []
    if isinstance(lims_raw, list):
        limitations = [str(item).strip() for item in lims_raw if str(item).strip()][:6]
    elif isinstance(lims_raw, str) and lims_raw.strip():
        limitations = [lims_raw.strip()]

    return StyleProfile(
        face=FaceProfile(
            shape=_coerce_enum(
                face_raw.get("shape"),
                FACE_SHAPES,
                {"long": "oblong", "diamond": "heart", "rectangle": "oblong"},
            ),  # type: ignore[arg-type]
            jaw_presence=_coerce_enum(
                face_raw.get("jaw_presence"),
                PRESENCE_LEVELS,
                {"low": "soft", "subtle": "soft", "high": "strong"},
            ),  # type: ignore[arg-type]
            cheekbone_presence=_coerce_enum(
                face_raw.get("cheekbone_presence"),
                PRESENCE_LEVELS,
                {"low": "soft", "subtle": "soft", "high": "strong"},
            ),  # type: ignore[arg-type]
        ),
        features=FeaturesProfile(
            visual_weight=_coerce_enum(
                feat_raw.get("visual_weight"),
                VISUAL_WEIGHT_LEVELS,
                {"light": "low", "moderate": "medium", "heavy": "high"},
            ),  # type: ignore[arg-type]
            contrast=_coerce_enum(
                feat_raw.get("contrast"),
                LOW_MED_HIGH_LEVELS,
                {"medium_high": "high", "low_medium": "low"},
            ),  # type: ignore[arg-type]
            softness=_coerce_enum(
                feat_raw.get("softness"),
                LOW_MED_HIGH_LEVELS,
                {"medium_high": "high", "low_medium": "low"},
            ),  # type: ignore[arg-type]
            brow_presence=_coerce_enum(
                feat_raw.get("brow_presence"),
                SUBTLE_PRESENCE_LEVELS,
                {"low": "subtle", "soft": "subtle", "high": "strong"},
            ),  # type: ignore[arg-type]
            eye_presence=_coerce_enum(
                feat_raw.get("eye_presence"),
                SUBTLE_PRESENCE_LEVELS,
                {"low": "subtle", "soft": "subtle", "high": "strong"},
            ),  # type: ignore[arg-type]
        ),
        hair=HairProfile(
            density=_coerce_enum(hair_raw.get("density"), LOW_MED_HIGH_LEVELS),  # type: ignore[arg-type]
            texture=_coerce_enum(
                hair_raw.get("texture"),
                HAIR_TEXTURES,
                {"slight_wave": "straight_slight_wave"},
            ),  # type: ignore[arg-type]
            length=_coerce_enum(hair_raw.get("length"), HAIR_LENGTHS),  # type: ignore[arg-type]
            current_style=str(hair_raw.get("current_style") or "自然日常发型").strip()[:160],
        ),
        photo_quality=PhotoQuality(
            lighting=str(pq_raw.get("lighting") or "室内自然光线").strip()[:120],
            angle=_coerce_enum(
                pq_raw.get("angle"),
                PHOTO_ANGLES,
                {"frontal": "front", "three_quarter": "slight_turn", "profile": "side"},
            ),  # type: ignore[arg-type]
            confidence=confidence,
        ),
        limitations=limitations,
    )
