from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from models import PlanComponents, PlanPosition, StylePlan, StyleProfile

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog" / "style-directions.yaml"

VIBE_ZH: dict[str, str] = {
    "clean": "清爽",
    "youthful": "少年感",
    "refined": "精致",
    "mature": "成熟",
    "structured": "利落",
    "relaxed": "松弛",
    "artsy": "文艺",
    "natural": "自然",
    "fresh": "干净",
    "simple": "简约",
    "friendly": "亲和",
    "minimal": "极简",
    "calm": "沉稳",
    "gentle": "温柔",
    "soft": "柔和",
    "approachable": "易亲近",
    "edgy": "先锋",
    "sharp": "锋利",
    "fashionable": "时髦",
    "classic": "经典",
    "timeless": "耐看",
}

FACE_SHAPE_ZH: dict[str, str] = {
    "oval": "鹅蛋脸轮廓",
    "round": "偏圆润脸型",
    "square": "方正下颌轮廓",
    "oblong": "偏修长脸型",
    "heart": "心形轮廓",
    "square_oval": "方圆适中轮廓",
}

COMPONENT_ZH: dict[str, str] = {
    # Hairstyles
    "korean_layered_middle_part": "韩系轻层次中分",
    "soft_curtain": "柔和八字刘海",
    "light_choppy_fringe": "轻薄碎刘海",
    "textured_side_part": "纹理三七侧分",
    "soft_exposed_forehead": "自然露额短发",
    "classic_side_part": "经典二八侧分",
    "long_korean_layers": "韩系中长层次发",
    "relaxed_middle_part": "松弛感自然中分",
    "soft_wavy_layers": "微卷松弛层次发",
    "short_textured_crop": "清爽纹理短碎发",
    "clean_short_layers": "利落层次短发",
    "clean_middle_part": "利落净面中分",
    "controlled_side_part": "克制收拢侧分",
    "minimal_short_cut": "极简干练短发",
    "soft_middle_part": "柔和蓬松中分",
    "light_wavy_fringe": "空气微卷刘海",
    "natural_layers": "自然顺滑层次发",
    "textured_exposed_forehead": "立体露额纹理发",
    "sharp_short_layers": "利落锋感短层次",
    "wet_texture_part": "微湿感线条分界",
    "soft_slick_back": "柔和半背头",
    "clean_exposed_forehead": "干净露额绅士短发",
    # Hair colors
    "natural_black": "自然黑发",
    "deep_brown": "深棕发色",
    "soft_dark_brown": "柔和暗棕",
    "dark_brown": "低调深褐",
    "cool_black": "冷调黑茶",
    "deep_ash_brown": "深灰棕",
    "soft_black": "雾感柔黑",
    "natural_brown": "自然暖棕",
    "muted_brown": "低饱和雾棕",
    "blue_black": "蓝调冷黑",
    "dark_ash": "暗灰冷棕",
    # Eyewear
    "thin_gunmetal_soft_square": "枪灰细框方圆镜",
    "clear_gray_frame": "透灰轻感镜框",
    "none": "无镜框（清爽露眉眼）",
    "thin_rectangular_titanium": "极细钛金属矩形镜",
    "gunmetal_frame": "枪灰半正式镜框",
    "browline": "经典眉线框眼镜",
    "thin_silver_round_square": "细银圆方框眼镜",
    "transparent_gray": "透明灰板材框",
    "light_titanium": "轻量原色钛框",
    "simple_thin_frame": "简约细金属镜框",
    "thin_titanium": "极简钛金属细框",
    "frameless": "无框轻量眼镜",
    "minimal_rectangular": "极简窄矩形镜框",
    "transparent_frame": "透明清爽镜框",
    "thin_round_square": "细边微圆方框",
    "light_silver": "浅银细边镜框",
    "dark_rectangular": "深色窄框造型镜",
    "sharp_metal_frame": "棱角金属镜框",
    "fashion_browline": "先锋感眉线镜框",
    "thin_gold_titanium": "细金钛金属镜框",
    "classic_rectangular": "经典窄长方框镜",
    # Outfits
    "clean_gray_white": "灰白清爽叠穿",
    "minimal_navy": "极简藏青衬衫领",
    "light_knit": "浅色细针织衫",
    "structured_charcoal": "炭灰挺括外套",
    "clean_navy": "利落深蓝休闲西装",
    "knit_polo": "质感针织 Polo",
    "cream_olive_relaxed": "米白橄榄绿松弛叠穿",
    "cardigan_layers": "宽松开衫层次穿搭",
    "muted_blue_oxford": "低饱和蓝牛津纺衬衫",
    "plain_white_tshirt": "重磅纯白圆领 T 恤",
    "navy_sweatshirt": "藏青简约卫衣",
    "simple_jacket": "干净短款轻夹克",
    "black_white_clean": "黑白极简利落内搭",
    "charcoal_overshirt": "炭灰挺括衬衫式外套",
    "dark_navy_knit": "深藏青高密针织",
    "soft_cream_knit": "奶白柔软圆领针织",
    "cardigan": "温和宽松针织开衫",
    "muted_blue_shirt": "雾霾蓝柔软衬衫",
    "dark_jacket": "暗色立体短夹克",
    "charcoal_layered": "深灰多层次叠穿",
    "deep_blue_street": "深蓝廓形潮流外套",
    "navy_blazer": "经典藏青单西外套",
    "tailored_trousers": "垂感合体西装领型穿搭",
}

MATURE_POOL = {"smart_mature", "classic_refined", "minimalist"}
RELAXED_POOL = {"city_boy", "soft_gentle", "fresh_casual", "korean_clean"}
EXPLORATION_POOL = {"urban_edgy", "minimalist", "classic_refined", "city_boy"}


@lru_cache(maxsize=4)
def load_catalog(catalog_path: Path = DEFAULT_CATALOG_PATH) -> list[dict[str, Any]]:
    if not catalog_path.exists():
        raise FileNotFoundError(f"风格目录文件不存在: {catalog_path}")
    raw = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or len(raw) < 4:
        raise ValueError("风格目录至少需要包含 4 个有效的 StyleDirection 模板")
    for entry in raw:
        if not isinstance(entry, dict) or not entry.get("id") or not entry.get("name"):
            raise ValueError(f"风格目录项缺少 id 或 name: {entry}")
        comps = entry.get("components") or {}
        for key in ("hairstyles", "hair_colors", "eyewear", "outfits"):
            if not isinstance(comps.get(key), list) or not comps[key]:
                raise ValueError(f"风格 {entry['id']} 缺少组件列表 {key}")
    return raw


def _derive_fit_weights(profile: StyleProfile, goal: str, strength: int) -> dict[str, float]:
    weights: dict[str, float] = {}

    vw = profile.features.visual_weight
    if vw in ("medium_high", "high"):
        weights["medium_high_visual_weight"] = 1.0
    if vw in ("low", "medium", "medium_high"):
        weights["medium_visual_weight"] = 0.85 if vw != "medium" else 1.0

    if profile.hair.density in ("medium", "high"):
        weights["medium_high_hair_density"] = 1.0 if profile.hair.density == "high" else 0.75

    if profile.hair.length in ("medium", "long"):
        weights["medium_hair_length"] = 1.0

    strong_signals = sum(
        1
        for val in (
            profile.features.brow_presence,
            profile.features.eye_presence,
            profile.face.jaw_presence,
        )
        if val == "strong"
    )
    if strong_signals >= 1:
        weights["strong_feature_presence"] = min(1.0, 0.65 + 0.35 * (strong_signals - 1))

    contrast = profile.features.contrast
    if contrast == "high":
        weights["high_contrast"] = 1.0
        weights["medium_high_contrast"] = 0.9
    elif contrast == "medium":
        weights["medium_high_contrast"] = 0.85
        weights["low_medium_contrast"] = 0.85
    elif contrast == "low":
        weights["low_medium_contrast"] = 1.0

    softness = profile.features.softness
    if softness == "high" or (profile.face.jaw_presence == "soft" and softness != "low"):
        weights["high_softness"] = 1.0
        weights["medium_softness"] = 0.85
    elif softness == "medium":
        weights["medium_softness"] = 0.9

    # Goal-driven fit weights
    goal_clean = (goal or "让 AI 推荐").strip()
    if goal_clean == "更清爽":
        weights["clean_goal"] = 1.35
        weights["youthful_goal"] = 1.15
        weights["low_maintenance_goal"] = 1.1
    elif goal_clean == "更成熟":
        weights["more_mature_goal"] = 1.35
        weights["mature_goal"] = 1.3
        weights["structured_goal"] = 1.15
        weights["refined_goal"] = 1.0
    elif goal_clean == "更有氛围":
        weights["relaxed_goal"] = 1.3
        weights["softer_goal"] = 1.15
        weights["refined_goal"] = 1.1
        weights["exploration_goal"] = 0.95
    else:
        # "让 AI 推荐": gentle boost aligned with natural facial balance
        weights["clean_goal"] = 0.75
        weights["refined_goal"] = 0.75
        if strong_signals >= 1 or contrast == "high":
            weights["more_mature_goal"] = 0.7
            weights["structured_goal"] = 0.65
        if softness in ("medium", "high"):
            weights["relaxed_goal"] = 0.75
            weights["softer_goal"] = 0.65
        if profile.hair.length == "short":
            weights["low_maintenance_goal"] = 0.75

    # Strength adjustments (1..5)
    clamped_strength = max(1, min(5, int(strength)))
    if clamped_strength <= 2:
        weights["low_maintenance_goal"] = weights.get("low_maintenance_goal", 0.0) + 0.6
        weights["clean_goal"] = weights.get("clean_goal", 0.0) + 0.35
    elif clamped_strength >= 4:
        boost = 0.45 * (clamped_strength - 3)
        weights["exploration_goal"] = weights.get("exploration_goal", 0.0) + boost + 0.35
        weights["structured_goal"] = weights.get("structured_goal", 0.0) + boost * 0.6
        weights["refined_goal"] = weights.get("refined_goal", 0.0) + boost * 0.5

    return weights


def _score_direction(direction: dict[str, Any], fit_weights: dict[str, float], profile: StyleProfile, strength: int) -> float:
    fit_tags = direction.get("fit") or []
    if not fit_tags:
        raw = 0.5
    else:
        matched = sum(fit_weights.get(tag, 0.0) for tag in fit_tags)
        raw = 0.52 + (matched / (len(fit_tags) * 1.15)) * 0.43

    intensity = float(direction.get("intensity", 0.3))
    clamped_strength = max(1, min(5, int(strength)))
    target_intensity = 0.15 + (clamped_strength - 1) * 0.15  # 0.15 .. 0.75
    raw -= abs(intensity - target_intensity) * 0.14

    # Penalize long-hair-centric direction slightly when hair is short & strength is low
    if direction["id"] == "city_boy" and profile.hair.length == "short" and clamped_strength <= 2:
        raw -= 0.06
    if direction["id"] == "fresh_casual" and profile.hair.length == "short" and clamped_strength <= 3:
        raw += 0.05

    return max(0.50, min(0.97, round(raw, 4)))


def _pick_hairstyle(candidates: list[str], profile: StyleProfile, strength: int) -> str:
    best = candidates[0]
    best_score = -999.0
    shape = profile.face.shape
    h_len = profile.hair.length
    h_tex = profile.hair.texture

    for idx, item in enumerate(candidates):
        s = -idx * 0.05  # mild preference for canonical order on ties
        is_short = any(k in item for k in ("short", "crop", "minimal_short"))
        is_long = "long" in item
        has_fringe = any(k in item for k in ("fringe", "curtain"))
        exposes_forehead = any(k in item for k in ("exposed_forehead", "slick_back", "side_part"))
        is_wavy = any(k in item for k in ("wavy", "textured", "relaxed"))

        if h_len == "short":
            if is_short and strength <= 3:
                s += 1.2
            if is_long and strength <= 3:
                s -= 1.4
        elif h_len == "long":
            if is_long or "layers" in item or "middle_part" in item:
                s += 0.9
            if is_short and strength <= 2:
                s -= 1.1
        elif h_len == "medium":
            if "middle_part" in item or "layers" in item or "side_part" in item:
                s += 0.6

        if shape in ("oblong", "heart") and has_fringe:
            s += 0.85
        elif shape in ("round", "square") and (exposes_forehead or "middle_part" in item):
            s += 0.75
        elif shape == "oval":
            s += 0.2

        if h_tex in ("wavy", "curly", "straight_slight_wave") and is_wavy:
            s += 0.55

        if strength >= 4 and any(k in item for k in ("wet", "sharp", "slick_back", "exposed_forehead")):
            s += 0.65
        elif strength <= 2 and any(k in item for k in ("wet", "sharp", "slick_back")):
            s -= 0.7

        if s > best_score:
            best_score = s
            best = item
    return best


def _pick_hair_color(candidates: list[str], profile: StyleProfile, strength: int) -> str:
    best = candidates[0]
    best_score = -999.0
    contrast = profile.features.contrast
    softness = profile.features.softness

    for idx, item in enumerate(candidates):
        s = -idx * 0.05
        is_natural_black = item in ("natural_black", "soft_black")
        is_cool_or_bold = item in ("cool_black", "blue_black", "dark_ash", "deep_ash_brown")
        is_warm_brown = "brown" in item and not is_cool_or_bold

        if strength <= 2:
            if is_natural_black:
                s += 1.5
            elif is_cool_or_bold:
                s -= 0.8
        elif strength == 3:
            if contrast == "high" and (is_natural_black or item == "cool_black"):
                s += 0.9
            elif softness in ("medium", "high") and is_warm_brown:
                s += 0.9
            elif is_natural_black:
                s += 0.5
        else:  # strength 4..5
            if is_cool_or_bold:
                s += 1.2
            elif is_warm_brown:
                s += 0.85

        if s > best_score:
            best_score = s
            best = item
    return best


def _pick_eyewear(candidates: list[str], profile: StyleProfile, strength: int) -> str:
    best = candidates[0]
    best_score = -999.0
    shape = profile.face.shape
    vw = profile.features.visual_weight

    for idx, item in enumerate(candidates):
        s = -idx * 0.05
        if item == "none":
            if strength == 1:
                s += 1.3
            elif profile.features.eye_presence == "strong" and strength <= 3:
                s += 0.7
            elif strength >= 4:
                s -= 0.6
        else:
            is_angular = any(k in item for k in ("rectangular", "sharp", "browline"))
            is_soft_round = any(k in item for k in ("round", "soft_square"))
            is_light = any(k in item for k in ("thin", "clear", "transparent", "frameless", "light"))

            if shape in ("round", "oval") and is_angular:
                s += 0.75
            elif shape in ("square", "square_oval") and (is_soft_round or is_light):
                s += 0.8

            if vw in ("low", "medium") and is_light:
                s += 0.6
            elif vw in ("medium_high", "high") and any(k in item for k in ("browline", "dark", "gunmetal", "sharp")):
                s += 0.65

            if strength >= 4 and any(k in item for k in ("fashion", "sharp", "dark", "gold")):
                s += 0.75
            elif strength <= 2 and is_light:
                s += 0.5

        if s > best_score:
            best_score = s
            best = item
    return best


def _pick_outfit(candidates: list[str], profile: StyleProfile, strength: int) -> str:
    best = candidates[0]
    best_score = -999.0
    contrast = profile.features.contrast
    softness = profile.features.softness

    for idx, item in enumerate(candidates):
        s = -idx * 0.05
        is_structured = any(k in item for k in ("structured", "blazer", "tailored", "overshirt", "jacket"))
        is_soft = any(k in item for k in ("knit", "cardigan", "cream", "tshirt", "sweatshirt"))
        is_layered_or_bold = any(k in item for k in ("layered", "street", "blazer", "dark_jacket"))

        if strength <= 2 and is_soft:
            s += 0.9
        elif strength == 3:
            if contrast == "high" and is_structured:
                s += 0.65
            elif softness == "high" and is_soft:
                s += 0.65
            else:
                s += 0.35
        else:  # strength 4..5
            if is_layered_or_bold or is_structured:
                s += 1.0

        if s > best_score:
            best_score = s
            best = item
    return best


def _build_reason(
    direction: dict[str, Any],
    position: PlanPosition,
    components: PlanComponents,
    profile: StyleProfile,
    goal: str,
    strength: int,
) -> str:
    traits: list[str] = []
    if profile.face.shape in FACE_SHAPE_ZH:
        traits.append(FACE_SHAPE_ZH[profile.face.shape])
    if profile.hair.density == "high":
        traits.append("充沛发量")
    elif profile.hair.density == "low":
        traits.append("轻盈发量")
    if profile.features.contrast == "high":
        traits.append("较高面部对比度")
    elif profile.features.softness == "high":
        traits.append("柔和五官线条")
    elif profile.features.visual_weight in ("medium_high", "high"):
        traits.append("较强五官存在感")
    elif profile.features.brow_presence == "strong" or profile.features.eye_presence == "strong":
        traits.append("清晰的眉眼重心")

    trait_phrase = "、".join(traits[:2]) if traits else "当前面部与发型基础"
    hair_zh = COMPONENT_ZH.get(components.hairstyle, components.hairstyle)
    outfit_zh = COMPONENT_ZH.get(components.outfit, components.outfit)
    goal_clean = (goal or "让 AI 推荐").strip()

    pos_lead = {
        "most_suitable": f"结合你的{trait_phrase}与「{goal_clean}」诉求，",
        "more_mature": f"在保留{trait_phrase}的基础上强化轮廓秩序感，",
        "softer_relaxed": f"顺应{trait_phrase}适当降低锐度与紧绷感，",
        "exploration": f"按改变强度 {max(1, min(5, int(strength)))}/5 拓展你的风格边界，",
    }[position]

    core = f"{pos_lead}以「{hair_zh}」搭配「{outfit_zh}」，塑造{direction['name']}气质。"
    if profile.photo_quality.confidence < 0.65 or profile.photo_quality.angle == "side":
        core += "（当前照片角度或光线信息有限，建议参考保守微调版本。）"
    return core


def build_plans(
    profile: StyleProfile | dict[str, Any],
    goal: str = "让 AI 推荐",
    strength: int = 3,
    catalog_path: Path = DEFAULT_CATALOG_PATH,
) -> list[dict[str, Any]]:
    """Select 4 differentiated StylePlans and dynamically compose components for each."""
    from models import normalize_profile

    prof = profile if isinstance(profile, StyleProfile) else normalize_profile(profile)
    clamped_strength = max(1, min(5, int(strength)))
    directions = load_catalog(catalog_path)
    fit_weights = _derive_fit_weights(prof, goal, clamped_strength)

    scored = [
        ( _score_direction(direction, fit_weights, prof, clamped_strength), direction )
        for direction in directions
    ]
    scored.sort(key=lambda pair: pair[0], reverse=True)

    chosen: dict[PlanPosition, tuple[float, dict[str, Any]]] = {}
    used_ids: set[str] = set()

    # 1. most_suitable: overall top match
    top_score, top_dir = scored[0]
    chosen["most_suitable"] = (top_score, top_dir)
    used_ids.add(top_dir["id"])

    # Helper to pick best remaining in a candidate pool (with fallback to all remaining)
    def pick_from_pool(pool: set[str], bonus_fn=None) -> tuple[float, dict[str, Any]]:
        pool_candidates = [
            (score + (bonus_fn(d) if bonus_fn else 0.0), score, d)
            for score, d in scored
            if d["id"] not in used_ids and d["id"] in pool
        ]
        if not pool_candidates:
            pool_candidates = [
                (score, score, d)
                for score, d in scored
                if d["id"] not in used_ids
            ]
        pool_candidates.sort(key=lambda item: item[0], reverse=True)
        _, base_score, best_dir = pool_candidates[0]
        used_ids.add(best_dir["id"])
        return base_score, best_dir

    # 2. more_mature
    chosen["more_mature"] = pick_from_pool(MATURE_POOL)

    # 3. softer_relaxed
    chosen["softer_relaxed"] = pick_from_pool(RELAXED_POOL)

    # 4. exploration: reward stylistic boldness when strength >= 3
    chosen["exploration"] = pick_from_pool(
        EXPLORATION_POOL,
        bonus_fn=lambda d: float(d.get("intensity", 0.25)) * (0.18 if clamped_strength >= 3 else 0.05),
    )

    ordered_positions: list[PlanPosition] = [
        "most_suitable",
        "more_mature",
        "softer_relaxed",
        "exploration",
    ]

    results: list[dict[str, Any]] = []
    prev_score = 1.0
    for idx, pos in enumerate(ordered_positions):
        raw_score, direction = chosen[pos]
        # Ensure clean display ordering for primary vs exploratory slots while preserving real score spread
        if idx == 0:
            display_score = round(max(0.82, min(0.96, raw_score)), 2)
        elif pos == "exploration":
            display_score = round(min(prev_score - 0.03, max(0.62, raw_score - 0.04)), 2)
        else:
            display_score = round(min(prev_score - 0.02, max(0.70, raw_score)), 2)
        prev_score = display_score

        comps_cfg = direction["components"]
        components = PlanComponents(
            hairstyle=_pick_hairstyle(comps_cfg["hairstyles"], prof, clamped_strength),
            hair_color=_pick_hair_color(comps_cfg["hair_colors"], prof, clamped_strength),
            eyewear=_pick_eyewear(comps_cfg["eyewear"], prof, clamped_strength),
            outfit=_pick_outfit(comps_cfg["outfits"], prof, clamped_strength),
        )

        vibes = [VIBE_ZH.get(v, v) for v in (direction.get("vibe") or [])]
        keywords = list(dict.fromkeys([*vibes[:3], (goal or "AI 推荐").strip()]))
        if len(keywords) < 2:
            keywords.append(direction["name"])

        plan = StylePlan(
            style_id=direction["id"],
            name=direction["name"],
            position=pos,
            score=display_score,
            components=components,
            keywords=keywords[:4],
            reason=_build_reason(direction, pos, components, prof, goal, clamped_strength),
            image_url=None,
        )
        results.append(plan.to_schema_dict())

    return results
