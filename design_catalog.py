"""Local, deterministic template descriptors. A missing tag is not proof of absence."""
from collections import Counter
import re


KINDS = {
    "infantry": "步兵", "cavalry": "骑兵", "chariot": "战车", "monstrous_infantry": "怪兽步兵",
    "monster": "怪兽", "artillery": "战争机器", "swarm": "虫群",
}
MELEE = {
    "greatsword": r"great_?swords?|zweihander|two_handed_swords?|sword_2h|2h_sword",
    "sword": r"swords?|swordsmen|blade|sabre|saber|scimitar|swordmasters?",
    "dual": r"dual|dualwield|dualwielding|twin_blades|paired_weapons",
    "spear": r"spears?|spearmen|spearman|spearelves|pikes?|pikemen|lances?",
    "halberd": r"halberds?|halberdiers?|glaives?",
    "axe": r"axes?|great_?axes?|axemen|axe_?infantry",
    "hammer": r"hammers?|warhammers?|hammerers?|greathammers?",
    "claw": r"claws?|talons?|unarmed|fists?|bite|teeth",
}
MISSILE = {
    "crossbow": r"crossbows?|crossbowmen|crossbowman|xbow|repeater_crossbows?",
    "bow": r"bows?|longbows?|shortbows?|archers?|bowmen|bowman|arrows?",
    "gun": r"guns?|handguns?|handgunners?|muskets?|rifles?|blunderbuss(?:es)?|arquebus(?:es)?|jezz?ails?",
    "pistol": r"pistols?|pistoliers?|pistoleers?",
    "javelin": r"javelins?|throwing_spears?",
    "throwing_axe": r"throwing_axes?|thrown_axes?|axe_throwers?",
    "magic_missile": r"magic(?:al)?_(?:missiles?|bolts?|projectiles?)|spell_projectile|fireballs?",
    "cannon": r"cannons?|cannonballs?|great_?cannons?|hellcannons?|carronades?",
    "catapult": r"catapults?|trebuchets?|grudge_throwers?",
}
EMPTY = {"", "none", "null", "no_shield", "no_weapon", "unshielded", "no_mount", "no_armour"}


def field(value):
    text = str(value or "").strip()
    return "" if text.lower() in EMPTY else text


def tokens(*values):
    return " ".join(re.sub(r"[^a-z0-9]+", "_", field(v).lower()) for v in values if v)


def has(text, pattern):
    # Key fragments must align with word boundaries. In particular crossbow != bow.
    return re.search(r"(?:^|[_ ])(?:" + pattern + r")(?:$|[_ ])", text) is not None


def unit_kind(groups, identity, mount, engine, monstrous):
    # Explicit group metadata takes precedence over abbreviated key fragments.
    for text in (groups, identity):
        if has(text, "chariots?|chariotry|chariot_missile|wch"):
            return "chariot"
        if has(text, "swarms?"):
            return "swarm"
        if has(text, "artillery|art|war_machines?|warmachines?|siege_engine"):
            return "artillery"
        if has(text, "monstrous_infantry|monster_infantry|inf_monster|mon_inf|inf_mon|minotaurs?|trolls?|rat_ogres?"):
            return "monstrous_infantry"
        if has(text, "cavalry|cav|mounted|horsemen|knights?"):
            return "cavalry"
        if has(text, "monster|monsters|mon|war_beasts?|warbeasts?|dragons?"):
            return "monster"
        if has(text, "infantry|inf") and not (engine or mount):
            return "monstrous_infantry" if monstrous else "infantry"
    if mount and not engine:
        return "cavalry"
    return ""


def classify(catalog, unit_dict):
    """Use key paths and table values instead of translated display names."""
    unit = unit_dict["id"]
    main = catalog.row("main_units", unit)
    if unit_dict.get("character") or main.get("caste") in ("lord", "hero") or main.get("is_naval"):
        return {"tags": [], "facts": {}}

    def row(table, key):
        return catalog.row(table, key) if key and table not in catalog.blocked else {}

    land = row("land_units", main.get("land_unit") or unit_dict.get("land"))
    mount = field(land.get("mount")) or field(main.get("mount"))
    engine = field(land.get("engine"))
    rider = field(land.get("man_entity"))
    entity = row("battle_entities", rider)
    steed = row("mounts", mount)
    animation = field(land.get("man_animation"))
    skeleton = field(row("battle_animations_table", animation).get("skeleton"))
    melee_key = field(land.get("primary_melee_weapon"))
    missile_key = field(land.get("primary_missile_weapon"))
    melee = row("melee_weapons", melee_key)
    missile = row("missile_weapons", missile_key)
    projectile_key = field(missile.get("default_projectile"))
    projectile = row("projectiles", projectile_key)
    facts = {
        "兵种类别": " / ".join(filter(None, (main.get("caste"), land.get("category"), land.get("class")))),
        "兵种分组": main.get("ui_unit_group_land"), "作战定位": land.get("ai_usage_group"),
        "近战武器": melee_key, "远程武器": missile_key, "弹体": projectile_key,
        "战斗实体": rider, "动画": animation, "骨骼": skeleton, "坐骑": mount, "坐骑动画": steed.get("animation"),
        "战争机器": engine, "盾牌": land.get("shield"), "语音": land.get("selection_vo"),
    }
    groups = tokens(main.get("caste"), main.get("ui_unit_group_land"), land.get("category"),
                    land.get("class"), land.get("ar_unit_category"), land.get("ai_usage_group"))
    identity = tokens(unit, land.get("key"), engine)
    kind = unit_kind(groups, identity, mount, engine, main.get("is_monstrous"))
    tags = {kind} if kind else set()
    anatomy = tokens(skeleton, rider, animation, entity.get("type"))
    locomotion = tokens(steed.get("entity"), mount, steed.get("animation")) if mount else anatomy
    if kind in ("monstrous_infantry", "monster") and has(
            anatomy + " " + identity, "giants?|trolls?|ogres?|minotaurs?|humanoid[a-z0-9]*|hu[0-9]+[a-z]?"):
        tags.add("large_humanoid")
    elif has(anatomy, "humanoid[a-z0-9]*|hu[0-9]+[a-z]?|human|elf|dwarf|man|woman") or kind == "infantry":
        tags.add("humanoid")
    if has(locomotion, "quadruped[a-z0-9]*|horse[a-z0-9]*|warhorse|wolf|wolves|lion|boar|bear|hound|tiger|stag"):
        tags.add("quadruped")
    if has(locomotion, "winged|wings|dragon|pegasus|wyvern|eagle|bat|bats|griffon|phoenix|harpies"):
        tags.add("winged")
    moving = row("battle_entities", steed.get("entity")) if mount else entity
    if moving.get("fly_speed", 0) > 0 or has(groups, "flying|flyer|flyers"):
        tags.add("flying")

    if melee_key:
        tags.add("melee")
        description = tokens(melee_key, melee.get("melee_weapon_type"), melee.get("audio_type"))
        if not any(has(description, pattern) for pattern in MELEE.values()):
            description = tokens(animation, land.get("class"), main.get("ui_unit_group_land"), unit)
        tags.update(k for k, pattern in MELEE.items() if has(description, pattern))
        if "greatsword" in tags:
            tags.discard("sword")
    if missile_key:
        tags.add("ranged")
        description = tokens(missile_key, projectile_key, missile.get("audio_type"), projectile.get("category"),
                             projectile.get("shot_type"), projectile.get("projectile_shot_type_display"),
                             projectile.get("projectile_audio"))
        if not any(has(description, pattern) for pattern in MISSILE.values()):
            description = tokens(animation, land.get("class"), main.get("ui_unit_group_land"), unit)
        tags.update(k for k, pattern in MISSILE.items() if has(description, pattern))
        if "crossbow" in tags:
            tags.discard("bow")
        if "pistol" in tags or "cannon" in tags:
            tags.discard("gun")
        if melee_key and (has(groups, "hybrid|mixed") or
                          min(land.get("melee_attack", 0), land.get("melee_defence", 0)) >= 30):
            tags.add("hybrid")
    for weapon in (melee, projectile):
        if weapon.get("is_magical"):
            tags.add("magic")
        if weapon.get("ignition_amount", 0) > 0:
            tags.add("fire")
        if weapon.get("bonus_v_large", 0) > 0:
            tags.add("anti_large")
        if weapon.get("bonus_v_infantry", 0) > 0:
            tags.add("anti_infantry")
        if weapon.get("ap_damage", 0) > 0 and weapon["ap_damage"] >= weapon.get("damage", 0):
            tags.add("ap")
    if main.get("can_siege") or projectile.get("can_damage_buildings"):
        tags.add("siege")
    if field(land.get("shield")):
        tags.add("shield")
    if unit_dict.get("values", {}).get("armour", 0) >= 80:
        tags.add("heavy_armour")
    if land.get("charge_bonus", 0) >= 40 or has(groups, "shock|charger"):
        tags.add("charge")
    if land.get("can_skirmish") or has(groups, "skirmish|skirmisher|skirmishers"):
        tags.add("skirmish")
    if has(groups, "support|healer|buff"):
        tags.add("support")
    if has(groups, "frontline|defensive|line_infantry") or (
            "melee" in tags and kind in ("infantry", "monstrous_infantry") and
            (land.get("melee_defence", 0) >= 35 or "shield" in tags and land.get("can_brace"))):
        tags.add("frontline")
    if has(groups, "assault|shock|offensive") or (
            "melee" in tags and ("charge" in tags or land.get("melee_attack", 0) >= 40)):
        tags.add("assault")
    if unit_dict.get("renown") or main.get("is_renown") or main.get("tier", 0) >= 3 or has(groups, "elite"):
        tags.add("elite")
    return {"tags": sorted(tags), "facts": {k:field(v) for k,v in facts.items() if field(v)}}


def diagnostics(catalog, units):
    """Bound the report size even for large packs. Unknown references remain explicit."""
    counts = {label:Counter() for label in ("兵种类别", "近战武器", "远程武器", "战斗实体", "动画", "骨骼", "坐骑")}
    kinds, missing = Counter(), {}
    for unit in units:
        if unit.get("character"):
            continue
        info = unit.get("design") or classify(catalog, unit)
        facts = info["facts"]
        kind = next((label for tag,label in KINDS.items() if tag in info["tags"]), "未分类")
        kinds[kind] += 1
        for label, counter in counts.items():
            if label in facts:
                counter[facts[label]] += 1
        tags = set(info["tags"])
        for label, unmet in (
            ("未识别单位形态", kind == "未分类"),
            ("无动画引用", not facts.get("动画")),
            ("无骨骼表对应项", not facts.get("骨骼")),
            ("无战斗实体引用", not facts.get("战斗实体")),
            ("无主武器引用", not facts.get("近战武器") and not facts.get("远程武器")),
            ("未识别近战武器类型", "melee" in tags and tags.isdisjoint(MELEE)),
            ("未识别远程武器类型", "ranged" in tags and tags.isdisjoint(MISSILE)),
            ("远程武器缺弹体", facts.get("远程武器") and not facts.get("弹体")),
        ):
            if unmet:
                missing.setdefault(label, []).append(unit["id"])
    lines = ["兵种定位 · 仅统计普通兵种（含精英）",
             "形态分布　" + "、".join(f"{label} {n}" for label,n in kinds.most_common()),
             "装备类型与战术定位采用字段和标识符推断。动画与骨骼为数据库引用，兼容性需另行验证。",
             "重甲 ≥ 80，冲锋加成 ≥ 40 或突击定位，破甲伤害 ≥ 普通伤害且大于零。"]
    for label,counter in counts.items():
        top = "、".join(f"{value} ×{n}" for value,n in counter.most_common(10))
        lines.append(f"{label} · {len(counter)} 种 / {sum(counter.values())} 个单位　{top}")
    for label,ids in missing.items():
        lines.append(f"{label} · {len(ids)} 个，示例　" + "、".join(ids[:8]))
    return lines
