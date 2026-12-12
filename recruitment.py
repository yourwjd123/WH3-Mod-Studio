"""Compile one independent unit and its faction-specific building recruitment."""
from collections import Counter
import base64
import binascii
from io import BytesIO
import math
import re

from campaign import Campaign
from game_data import DATA_EFFECTS, GameData

BUILDINGS = "building_units_allowed"
PERMISSIONS = "units_to_exclusive_faction_permissions"


RECRUIT_TABLES = {BUILDINGS, PERMISSIONS, "unit_variants", "factions", "building_levels", "building_chains"}
AI_QUALITIES = "cdir_military_generator_unit_qualities"
AI_FUNCTIONS = "unit_quality_progression_functions"
AI_PREFERENCE = {"normal": 0, "high": 0.15, "very_high": 0.30}


def add_ai_preference(compiler, template, unit, preference):
    """Copy template roles and adjust only the new unit's generator quality."""
    catalog = compiler.catalog
    candidates = catalog.tables.get(AI_QUALITIES, {})
    boost = AI_PREFERENCE[preference]
    rows = [(ref, row) for ref, (_, row) in candidates.items()
            if row["unit_key"] == template] if AI_QUALITIES in compiler.ready else []
    if boost and not rows:
        issue = compiler.table_issue({AI_QUALITIES})
        raise ValueError(issue or "该模板缺少原版 AI 编成记录。请选择「普通」或更换模板。")
    functions = {}
    cost = catalog.row("main_units", template).get("multiplayer_cost", 0)
    for ref, row in rows:
        quality = row["quality"]
        if boost and isinstance(quality, int):
            quality = min(2_147_483_647, quality + max(1, math.ceil(abs(quality) * boost)))
        elif boost:
            issue = compiler.table_issue({AI_FUNCTIONS})
            function = catalog.row(AI_FUNCTIONS, quality)
            if not function or issue:
                raise ValueError(issue or "模板引用的原版 AI 质量函数缺失。")
            if quality not in functions:
                function_key = compiler.key("ai_quality", unit + "/" + quality)
                base_value = cost * function["slope"] + function["offset"]
                offset = function["offset"] + max(1, abs(base_value) * boost)
                compiler.add(AI_FUNCTIONS, quality, key=function_key, offset=offset)
                functions[quality] = function_key
            quality = functions[quality]
        compiler.add(AI_QUALITIES, ref, unit_key=unit, quality=quality)
# Standard settlement chains may also be available through occupation or
# conversion, so the faction gate is placed on each recruitment record.
SETTLEMENT_NAME = re.compile(r"(?:^|_)settlement(?:_|$)")
CORE_CATEGORY = re.compile(r"^(?:wh\w*?_)?(?:primary(?:_slot)?|settlement(?:_main|_primary|_major|_minor)?)$")


CORE_NAME = re.compile(r"(?:^|_)(?:settlement_(?:major|minor|main|primary)|(?:major|minor|main)_settlement|primary_slot)(?:_|$)")


def settlement_index(catalog):
    levels = catalog.tables["building_levels"]
    primary = {
        levels[key][1]["chain"] for row in catalog.rows("start_pos_settlements")
        if (key := row.get("primary_building")) in levels
    }
    unlocks = {r["building_chain"] for r in catalog.rows("campaign_building_chain_slot_unlocks")
               if r.get("active_slot_count", r.get("secondary_building_slot_unlock_count", 0)) > 0}
    linked = {r["building_chain"] for r in catalog.rows("settlement_type_to_building_chains_junctions")
              if not r.get("exclude")}
    matches, samples, categories = Counter(), [], Counter()
    chains = set(primary)
    for row in catalog.rows("building_chains"):
        chain = row["key"]
        category = row.get("chain_category") or ""
        categories[category or "(空)"] += 1
        if row.get("is_foreign_slot_chain") or row.get("optional_required_horde_commander"):
            chains.discard(chain)
            continue
        parent = row.get("building_superchain", "")
        names = [chain.lower(), parent.lower()]
        settlement = any(SETTLEMENT_NAME.search(n) for n in names)
        core = any(CORE_NAME.search(n) for n in names)
        fixed = row.get("can_be_dismantled") is False
        if fixed:
            matches["不可拆除"] += 1
        if len(samples) < 12 and (settlement or fixed or chain in unlocks):
            samples.append(f"{chain} / {parent} / {category}")
        signals = {"开局主城": chain in primary, "核心类别": bool(CORE_CATEGORY.fullmatch(category.lower())),
                   "主城或小城": core, "固定城镇": fixed and settlement,
                   "解锁建筑槽": chain in unlocks and (fixed or settlement or chain in linked),
                   "城镇类型关联": chain in linked and settlement}
        for reason,matched in signals.items():
            if matched:
                matches[reason] += 1
                chains.add(chain)
    records = [(r["level_name"],r["level"]) for _,r in levels.values()
               if r["chain"] in chains and 1 <= r["level"] <= 5]
    details = [f"开局主链 {len(primary)} · 槽位解锁链 {len(unlocks)} · 城镇类型关联链 {len(linked)}",
               "判定统计 "+str(dict(matches)), "建筑类别 "+str(dict(categories.most_common(30))),
               "等级分布 "+str(dict(Counter(r["level"] for _,r in levels.values()))),
               "建筑链 / 上级链 / 类别", *samples, "核心建筑样本 "+str(sorted(records)[:15])]
    return records, details


def settlement_buildings(catalog, minimum):
    records, _ = settlement_index(catalog)
    return sorted(key for key,level in records if level >= minimum)


def recruitment_status(catalog):
    """Check common dependencies once per load, without editing any game records."""
    blocked = RECRUIT_TABLES & catalog.blocked
    missing = {name for name in RECRUIT_TABLES - blocked if not catalog.tables.get(name)}
    issues = []
    if blocked:
        issues.append("无法解析 " + "、".join(sorted(blocked)))
    if missing:
        issues.append("缺少记录 " + "、".join(sorted(missing)))
    counts, details = {}, []
    if not issues:
        records, details = settlement_index(catalog)
        for tier in range(1, 6):
            counts[str(tier)] = sum(level >= tier for _,level in records)
        if not counts["1"]:
            issues.append("未识别到城镇核心建筑")
    return {"issue": "；".join(issues), "counts": counts, "details": details}


def custom_card(catalog, template, factions, encoded):
    if not encoded:
        return None
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not isinstance(encoded, str) or len(encoded) > 900_000:
        raise ValueError("自定义兵牌过大，请重新导入图片。")
    try:
        with Image.open(BytesIO(base64.b64decode(encoded, validate=True)), formats=["PNG"]) as source:
            if max(source.size) > 512:
                raise ValueError("工程中的兵牌预览尺寸无效，请重新导入。")
            image = source.convert("RGBA")
    except (binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("无法读取工程中的自定义兵牌。") from error
    size = (144, 200)
    for faction in ("", *sorted(factions)):
        try:
            original = catalog.card(template, faction)
            if original:
                with Image.open(BytesIO(original[0])) as reference:
                    size = reference.size
                break
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
    output = BytesIO()
    ImageOps.fit(image, size, Image.Resampling.LANCZOS).save(output, "PNG")
    return output.getvalue()


def compile_unit(catalog, name, settings, attributes, effects):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,69}", name):
        raise ValueError("Mod 文件名请使用英文、数字、下划线或连字符。")
    if not isinstance(settings, dict):
        raise ValueError("新兵种配置无效。")
    template, key, title, recruits = (settings.get(field) for field in
                                      ("template", "key", "title", "recruits"))
    if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{2,79}", key):
        raise ValueError("新兵种 ID 须为 3–80 个小写英文字母、数字或下划线，并以字母开头。")
    if not isinstance(title, str) or not title.strip() or len(title) > 120:
        raise ValueError("请填写 1–120 字的新兵种名称。")
    scope = settings.get("recruitScope", "specified")
    ai_stats = settings.get("aiStats", True)
    ai_effects = settings.get("aiEffects", "native")
    if scope not in ("specified", "player", "combined") or type(ai_stats) is not bool or ai_effects not in ("native", "all", "none"):
        raise ValueError("招募范围或 AI 继承设置无效。")
    if scope == "player":
        recruits, ai_stats, ai_effects = [], True, "none"
    if not isinstance(recruits, list) or not int(scope != "player") <= len(recruits) <= 100 or not all(isinstance(f, str) for f in recruits):
        raise ValueError("请指定 1–100 个招募派系。")
    recruits = set(recruits)
    preference = "normal" if scope == "player" else settings.get("aiPreference", "normal")
    if not isinstance(preference, str) or preference not in AI_PREFERENCE:
        raise ValueError("AI 招募偏好无效。")
    minimum = settings.get("minimum")
    if type(minimum) is not int or not 1 <= minimum <= 5:
        raise ValueError("最低城镇等级必须在 1–5 级之间。")
    catalog_view = catalog.describe()
    profile = next((unit for unit in catalog_view["units"] if unit["id"] == template), None)
    if not isinstance(template, str) or not profile or profile["character"]:
        raise ValueError("请选择普通战斗兵种作为模板。")
    if any(key in catalog.tables[table] for table in ("main_units", "land_units")):
        raise ValueError("新兵种 ID 与原版记录冲突。")
    if not isinstance(attributes, dict) or not isinstance(effects, dict) or (attributes.keys() | effects.keys()) - {template}:
        raise ValueError("每次新兵种导出仅接受当前模板的编辑。")
    values, bonuses = attributes.get(template, {}), effects.get(template, {})
    if not isinstance(values, dict) or not values.keys() <= set(profile["data_editable"]):
        raise ValueError("存在当前模板不支持的兵种属性。")
    if not isinstance(bonuses, dict) or not bonuses.keys() <= set(profile["data_effects"]):
        raise ValueError("存在当前模板不支持的兵种加成。")

    compiler = GameData(catalog, name)
    issue = compiler.table_issue(RECRUIT_TABLES)
    if issue:
        raise ValueError(issue)
    factions = {faction["id"] for faction in catalog_view["factions"]}
    if not recruits <= factions:
        raise ValueError("指定的战役派系无效。")
    buildings = settlement_buildings(catalog, minimum)
    if not buildings:
        raise ValueError(f"原版数据中未识别到 {minimum}–5 级城镇核心建筑，请检查游戏版本。")
    source = min(catalog.rows(BUILDINGS), key=lambda row: row["key"])["key"]
    building_ids = set(catalog.tables[BUILDINGS])
    native = {k:v for k,v in bonuses.items() if k in DATA_EFFECTS}
    scripted = {k:v for k,v in bonuses.items() if k not in DATA_EFFECTS}
    split = bool(recruits and ((values and not ai_stats) or (native and ai_effects == "none")))
    ai_key = compiler.key("ai", key) if split else key
    if split and any(ai_key in catalog.tables[t] for t in ("land_units", "main_units")):
        raise ValueError("AI 兵种 ID 冲突。")
    if scope != "specified" or split or ai_effects == "all":
        compiler.recruitment = {
            "unit": key, "any_player": scope != "specified",
            "list": {f:True for f in sorted(recruits)}, "ai_effects": ai_effects == "all",
        }
        if split:
            compiler.recruitment["ai_unit"] = ai_key
    if recruits:
        add_ai_preference(compiler, template, ai_key, preference)

    variants = {(row["unit"], row["faction"]): ref
                for ref, (_, row) in catalog.tables["unit_variants"].items()
                if row["unit"] in (template, profile["land"])}
    if not variants:
        raise ValueError("模板缺少可复用的原版外观记录，请选择其他普通兵种。")
    card = custom_card(catalog, template, recruits, settings.get("card"))
    card_key = f"{key}_unit_card"
    all_factions = sorted(row["key"] for row in catalog.rows("factions"))
    for record in ([key, ai_key] if split else [key]):
        ai_only = record != key
        dynamic = not ai_only and scope != "specified"
        # A blank faction means one shared source per building. Lua narrows it
        # to the actual campaign player and, for shared records, the AI list.
        for faction in ([""] if dynamic else sorted(recruits)):
            for building in buildings:
                row_id = compiler.numeric_id(f"{record}/{faction}/{building}", building_ids)
                compiler.add(BUILDINGS, source, key=row_id, unit=record, building=building,
                             faction=faction, conditions=0, XP=0, enabled=True)
        for faction in all_factions:
            compiler.add(PERMISSIONS, key=record, faction=faction, allowed=dynamic or faction in recruits)
        for faction in [None, *sorted(recruits)]:
            ref = next((variants[item] for item in
                        ((template, faction), (profile["land"], faction), (template, None),
                         (profile["land"], None), (template, ""), (profile["land"], ""))
                        if item in variants), None)
            if ref is None and faction is None:
                ref = next(iter(variants.values()))
            if ref is not None:
                card_patch = {"unit_card": card_key} if card else {}
                compiler.add("unit_variants", ref, unit=record, faction=faction, **card_patch)

        compiler.data_unit(profile, {} if ai_only and not ai_stats else values,
                           {} if ai_only and ai_effects == "none" else native, new_unit=record)
        if not ai_only or ai_effects == "all":
            Campaign.compile_unit(compiler, profile | {"id": record, "name": title.strip()}, {}, scripted)
        for table in ("main_units", "land_units"):
            compiler.labels[f"{table}_onscreen_name_{record}"] = title.strip()
    files = compiler.build()
    if card:
        files[f"ui/units/icons/{card_key}.png"] = card
    return files
