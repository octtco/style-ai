from __future__ import annotations

from functools import lru_cache
import hashlib
from pathlib import Path
import re
from typing import Any, Optional

import yaml

DEFAULT_MALE_CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog" / "components_male.yaml"
COMPONENT_GROUPS: tuple[str, ...] = ("hairstyles", "eyewear", "outfits")
HAIR_LENGTH_ORDER: dict[str, int] = {
    "very_short": 0,
    "short": 1,
    "medium": 2,
    "long": 3,
}
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_WORD_RE = re.compile(r"[a-z]+")

IDENTITY_CONTRACT = (
    "Edit the supplied portrait of the same person. Preserve the original "
    "facial proportions, jawline, eye shape, nose, lips, apparent age, "
    "skin tone and natural skin texture. Keep the person's recognizable "
    "identity and natural hairline."
)

PRESENTATION_CONTRACT = (
    "Keep the original camera viewpoint, head angle and natural expression. "
    "Use soft neutral daylight, an uncluttered neutral background, "
    "realistic hair texture and natural skin detail. "
    "Present a believable head-and-shoulders portrait with consistent "
    "framing and photographic realism."
)

RETRY_CORRECTIONS: dict[str, str] = {
    "identity_drift": (
        "Prioritize faithful facial identity above styling intensity. "
        "Maintain the original facial geometry and skin detail."
    ),
    "appearance_drift": (
        "Maintain the person's original apparent age and "
        "recognizable personal appearance."
    ),
    "eyewear_artifact": (
        "Render the requested final eyewear state as one coherent "
        "physical result with naturally positioned frames or bare eyes."
    ),
    "severe_artifact": (
        "Render a coherent natural portrait with realistic facial "
        "anatomy, hair edges and clothing structure."
    ),
}


def _clean_text(value: Any) -> str:
    return " ".join(str(value or "").strip().split())


def load_male_catalog(
    catalog_path: Path = DEFAULT_MALE_CATALOG_PATH,
) -> tuple[dict[str, Any], dict[str, dict[str, dict[str, Any]]], str]:
    """Load, validate, and index catalog/components_male.yaml."""
    if not catalog_path.exists():
        raise FileNotFoundError(f"男士组件词典不存在: {catalog_path}")

    raw_bytes = catalog_path.read_bytes()
    digest = hashlib.sha256(raw_bytes).hexdigest()[:12]
    raw_catalog = yaml.safe_load(raw_bytes.decode("utf-8"))
    if not isinstance(raw_catalog, dict):
        raise ValueError("components_male.yaml 根节点必须是映射对象")

    catalog_index: dict[str, dict[str, dict[str, Any]]] = {}
    for group in COMPONENT_GROUPS:
        items = raw_catalog.get(group)
        if not isinstance(items, list) or not items:
            raise ValueError(f"组件分类 {group} 必须为非空列表")
        group_map: dict[str, dict[str, Any]] = {}
        for item in items:
            if not isinstance(item, dict):
                raise ValueError(f"组件分类 {group} 中存在非对象条目")
            cid = str(item.get("id") or "").strip()
            if not cid:
                raise ValueError(f"组件分类 {group} 中存在缺少 id 的条目")
            if cid in group_map:
                raise ValueError(f"组件分类 {group} 存在重复 id: {cid}")
            for req_key in ("name", "description", "visual_intents", "attributes", "requirements", "styling_notes", "tip"):
                if req_key not in item:
                    raise ValueError(f"组件 {group}:{cid} 缺少字段 {req_key}")
            if not _clean_text(item.get("description")):
                raise ValueError(f"组件 {group}:{cid} 的 description 不能为空")
            palette = item.get("palette")
            if palette is None:
                item["palette"] = []
                palette = []
            if not isinstance(palette, list):
                raise ValueError(f"组件 {group}:{cid} 的 palette 必须为列表")
            for swatch in palette:
                if not isinstance(swatch, dict) or not _HEX_COLOR_RE.match(str(swatch.get("hex") or "")):
                    raise ValueError(f"组件 {group}:{cid} 包含非法色盘 hex: {swatch}")
            group_map[cid] = item
        catalog_index[group] = group_map

    if "none" not in catalog_index["eyewear"] or "keep_original" not in catalog_index["eyewear"]:
        raise ValueError("eyewear 组件库必须包含 none 与 keep_original")

    return raw_catalog, catalog_index, digest


@lru_cache(maxsize=4)
def get_male_catalog(
    catalog_path: Path = DEFAULT_MALE_CATALOG_PATH,
) -> tuple[dict[str, Any], dict[str, dict[str, dict[str, Any]]], str]:
    return load_male_catalog(catalog_path)


def project_catalog_for_planner(raw_catalog: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Return the planner-visible projection of the component catalog."""
    projected: dict[str, list[dict[str, Any]]] = {}
    for group in COMPONENT_GROUPS:
        projected[group] = [
            {
                "id": item["id"],
                "name": item["name"],
                "style_family": item.get("style_family", ""),
                "description": _clean_text(item["description"]),
                "visual_intents": list(item.get("visual_intents") or []),
                "attributes": item.get("attributes") or {},
                "requirements": item.get("requirements") or {},
                "styling_notes": item.get("styling_notes") or {},
            }
            for item in raw_catalog[group]
        ]
    return projected


def build_component_details(
    plan: dict[str, Any],
    catalog_index: dict[str, dict[str, dict[str, Any]]],
) -> dict[str, dict[str, Any]]:
    """Derive deterministic frontend display details strictly from the catalog."""
    comps = plan.get("components") or {}
    mapping = (
        ("hairstyle", "hairstyles"),
        ("eyewear", "eyewear"),
        ("outfit", "outfits"),
    )
    details: dict[str, dict[str, Any]] = {}
    for field_name, group_name in mapping:
        cid = comps.get(field_name)
        item = catalog_index[group_name][cid]
        palette = [
            {"name": str(sw["name"]).strip(), "hex": str(sw["hex"]).strip()}
            for sw in (item.get("palette") or [])
            if isinstance(sw, dict) and _HEX_COLOR_RE.match(str(sw.get("hex") or ""))
        ]
        details[field_name] = {
            "name": str(item["name"]).strip(),
            "tip": _clean_text(item["tip"]),
            "palette": palette,
        }
    return details


def build_hair_instruction(hair_item: dict[str, Any]) -> str:
    desc = _clean_text(hair_item["description"])
    return (
        "Replace the current hairstyle with the following hairstyle:\n"
        f"{desc}\n"
        "Keep the original hair color and believable natural hair density."
    )


def build_eyewear_instruction(wears_glasses: str, eyewear_item: dict[str, Any]) -> str:
    """Deterministic 3x3 eyewear state machine (yes/no/unknown x none/keep_original/frame)."""
    source = (wears_glasses or "unknown").strip().lower()
    if source not in {"yes", "no", "unknown"}:
        raise ValueError(f"不支持的 wears_glasses 状态: {wears_glasses}")

    eyewear_id = str(eyewear_item.get("id") or "").strip()
    target = str((eyewear_item.get("attributes") or {}).get("action_target") or "").strip()
    if not target:
        if eyewear_id == "none":
            target = "bare"
        elif eyewear_id == "keep_original":
            target = "preserve"
        else:
            target = "frame"

    desc = _clean_text(eyewear_item["description"])

    if source == "yes":
        if target == "bare":
            return (
                "Remove the existing glasses completely and show the original "
                "unobstructed eyes and eyebrows naturally."
            )
        if target == "preserve":
            return "Preserve the original glasses exactly as worn in the input portrait."
        return (
            "Replace the existing glasses completely.\n"
            "Final eyewear: a single pair matching this description:\n"
            f"{desc}"
        )

    if source == "no":
        if target == "bare":
            return "Keep the face without glasses."
        if target == "preserve":
            raise ValueError("原图未佩戴眼镜时不允许选择 keep_original")
        return (
            "Add eyewear naturally fitted to the face.\n"
            "Final eyewear: a single pair matching this description:\n"
            f"{desc}"
        )

    # source == "unknown"
    if target == "bare":
        return (
            "The final portrait should show the person without glasses, "
            "with the original eyes and eyebrows clearly visible."
        )
    if target == "preserve":
        return (
            "Preserve the original eyewear appearance exactly as shown in "
            "the reference image, including the absence of eyewear if none is present."
        )
    return (
        "Ensure the final portrait shows eyewear naturally fitted to the face.\n"
        "Final eyewear: a single pair matching this description:\n"
        f"{desc}"
    )


def expected_qc_eyewear_state(wears_glasses: str, eyewear_id: str) -> str:
    if eyewear_id == "none":
        return "no glasses"
    if eyewear_id == "keep_original":
        if wears_glasses == "yes":
            return "one pair of glasses (same original glasses as reference image)"
        return "same eyewear appearance as reference image (preserve original glasses if present, or bare eyes if none)"
    return "one pair of glasses"


def build_outfit_instruction(outfit_item: dict[str, Any]) -> str:
    desc = _clean_text(outfit_item["description"])
    return (
        "Replace the visible upper-body clothing.\n"
        "Target clothing:\n"
        f"{desc}\n"
        "Maintain the person's natural shoulder proportions and body shape."
    )


def derive_safe_visual_intent(
    plan: dict[str, Any],
    catalog_index: dict[str, dict[str, dict[str, Any]]],
) -> str:
    """Derive safe aesthetic descriptors grounded in catalog visual_intents."""
    comps = plan.get("components") or {}
    hair = catalog_index["hairstyles"][comps["hairstyle"]]
    glasses = catalog_index["eyewear"][comps["eyewear"]]
    outfit = catalog_index["outfits"][comps["outfit"]]

    allowed_vocab: set[str] = set()
    for group in COMPONENT_GROUPS:
        for item in catalog_index[group].values():
            for token in item.get("visual_intents") or []:
                allowed_vocab.add(str(token).strip().lower())

    raw_intent = _clean_text(plan.get("visual_intent"))
    candidate_words = _WORD_RE.findall(raw_intent.lower())
    connectors = {"and", "yet", "but"}
    meaningful_words = [w for w in candidate_words if w not in connectors]

    if meaningful_words and len(meaningful_words) <= 4 and all(w in allowed_vocab for w in meaningful_words):
        deduped = list(dict.fromkeys(meaningful_words))
        if len(deduped) == 1:
            return deduped[0]
        return ", ".join(deduped[:-1]) + f" and {deduped[-1]}"

    # Fallback strictly to curated component intents
    pooled: list[str] = []
    for item in (hair, outfit, glasses):
        for token in item.get("visual_intents") or []:
            cleaned = str(token).strip().lower()
            if cleaned and cleaned not in pooled:
                pooled.append(cleaned)
    chosen = pooled[:3] if pooled else ["clean", "natural", "refined"]
    if len(chosen) == 1:
        return chosen[0]
    return ", ".join(chosen[:-1]) + f" and {chosen[-1]}"


def build_image_prompt(
    diagnosis: dict[str, Any],
    plan: dict[str, Any],
    catalog_index: dict[str, dict[str, dict[str, Any]]],
    retry_reason: Optional[str] = None,
) -> str:
    """Assemble the complete, deterministic English image-editing prompt."""
    comps = plan["components"]
    hair = catalog_index["hairstyles"][comps["hairstyle"]]
    glasses = catalog_index["eyewear"][comps["eyewear"]]
    outfit = catalog_index["outfits"][comps["outfit"]]

    safe_intent = derive_safe_visual_intent(plan, catalog_index)

    parts = [
        IDENTITY_CONTRACT,
        build_hair_instruction(hair),
        build_eyewear_instruction(diagnosis.get("wears_glasses", "unknown"), glasses),
        build_outfit_instruction(outfit),
        f"Create an overall impression that is {safe_intent}.",
        PRESENTATION_CONTRACT,
    ]
    if retry_reason:
        correction = RETRY_CORRECTIONS.get(retry_reason)
        if correction:
            parts.append(correction)

    return "\n\n".join(parts)
