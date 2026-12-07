"""Compile one independent unit and its faction-specific building recruitment."""
import re

from campaign import Campaign
from game_data import DATA_EFFECTS, GameData

BUILDINGS = "building_units_allowed"
PERMISSIONS = "units_to_exclusive_faction_permissions"


def building_sources(catalog, faction):
    if not hasattr(catalog, "recruitment_rosters"):
        _, catalog.recruitment_rosters = catalog.build_rosters()
    roster = catalog.recruitment_rosters.get(faction, set())
    # Prefer an explicit faction row, then the least restrictive source
    # available for the selected building.
    sources = {}
    for row in catalog.rows(BUILDINGS):
        owner = row["faction"]
        if not row["enabled"] or (owner and owner != faction) or (not owner and row["unit"] not in roster):
            continue
        building = row["building"]
        order = (owner != faction, row["conditions"] > 0, row["key"])
        if building not in sources or order < sources[building][0]:
            sources[building] = (order, row)
    return {building: row for building, (_, row) in sources.items()}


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
    if not isinstance(recruits, dict) or not recruits or len(recruits) > 100:
        raise ValueError("请指定 1–100 个派系及各自的招募建筑。")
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
    issue = compiler.table_issue({BUILDINGS, PERMISSIONS, "unit_variants", "factions"})
    if issue:
        raise ValueError(issue)
    factions = {faction["id"] for faction in catalog_view["factions"]}
    if not recruits.keys() <= factions:
        raise ValueError("指定的战役派系无效。")
    building_ids = set(catalog.tables[BUILDINGS])
    for faction, building in sorted(recruits.items()):
        row = building_sources(catalog, faction).get(building) if isinstance(building, str) else None
        if not row:
            raise ValueError(f"{faction} 没有可用的指定招募建筑。")
        compiler.add(BUILDINGS, row["key"], key=compiler.numeric_id(f"{key}/{faction}", building_ids),
                     unit=key, faction=faction)
    # Faction-scoped building rows provide the recruitment source. Permissions
    # are also explicit, including for factions sharing the same military group.
    for faction in sorted(row["key"] for row in catalog.rows("factions")):
        compiler.add(PERMISSIONS, key=key, faction=faction, allowed=faction in recruits)

    variants = {(row["unit"], row["faction"]): ref
                for ref, (_, row) in catalog.tables["unit_variants"].items()
                if row["unit"] in (template, profile["land"])}
    if not variants:
        raise ValueError("模板缺少可复用的原版外观记录，请选择其他普通兵种。")
    for faction in [None, *sorted(recruits)]:
        ref = next((variants[item] for item in
                    ((template, faction), (profile["land"], faction), (template, None),
                     (profile["land"], None), (template, ""), (profile["land"], ""))
                    if item in variants), None)
        if ref is None and faction is None:
            ref = next(iter(variants.values()))
        if ref is not None:
            compiler.add("unit_variants", ref, unit=key, faction=faction)

    compiler.data_unit(profile, values, {field: value for field, value in bonuses.items()
                                        if field in DATA_EFFECTS}, new_unit=key)
    Campaign.compile_unit(compiler, profile | {"id": key, "name": title.strip()}, {},
                          {field: value for field, value in bonuses.items() if field not in DATA_EFFECTS})
    for table in ("main_units", "land_units"):
        compiler.labels[f"{table}_onscreen_name_{key}"] = title.strip()
    return compiler.build()
