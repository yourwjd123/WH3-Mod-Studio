"""Editor fields and campaign effect mappings."""
# Label, original table and column, accepted range, unit-set bonus, conversion.
FIELDS = {
    "armour": ("护甲", "land_units", "armour", 0, 1000, "armour_mod", "delta"),
    "morale": ("领导力", "land_units", "morale", 0, 1000, "morale", "delta"),
    "melee_attack": ("近战攻击", "land_units", "melee_attack", 0, 1000, "melee_attack_mod", "delta"),
    "melee_defence": ("近战防御", "land_units", "melee_defence", 0, 1000, "melee_defence_mod", "delta"),
    "charge_bonus": ("冲锋加成", "land_units", "charge_bonus", 0, 1000, "charge_add", "delta"),
    "run_speed": ("跑速（游戏面板）", "battle_entities", "run_speed", .1, 500, "mod_land_movement_battle", "percent"),
    "melee_damage": ("近战普通伤害", "melee_weapons", "damage", 0, 10000, "melee_damage_mod_add", "delta"),
    "melee_ap": ("近战破甲伤害", "melee_weapons", "ap_damage", 0, 10000, "melee_damage_ap_mod_add", "delta"),
    "melee_large": ("近战反大型加成", "melee_weapons", "bonus_v_large", 0, 1000, "", ""),
    "melee_infantry": ("近战反步兵加成", "melee_weapons", "bonus_v_infantry", 0, 1000, "", ""),
    "bonus_hit_points": ("每模型额外生命值", "land_units", "bonus_hit_points", 0, 1000000, "", ""),
    "num_men": ("编制人数", "main_units", "num_men", 1, 500, "", ""),
    "recruitment_cost": ("招募费用", "main_units", "recruitment_cost", 0, 1000000, "cost_mod", "percent"),
    "upkeep_cost": ("维持费用", "main_units", "upkeep_cost", 0, 1000000, "upkeep_mod", "percent"),
    "accuracy": ("射击精度", "land_units", "accuracy", 0, 1000, "", ""),
    "spread": ("弹丸散布", "projectiles", "spread", 0, 1000, "", ""),
    "calibration_area": ("校准范围", "projectiles", "calibration_area", 0, 1000, "", ""),
    "calibration_distance": ("校准距离", "projectiles", "calibration_distance", 0, 5000, "", ""),
    "primary_ammo": ("主武器弹药", "land_units", "primary_ammo", 0, 100000, "ammo_mod", "percent"),
    "range": ("射程", "projectiles", "effective_range", 1, 5000, "range_mod", "percent"),
    "reload_time": ("弹丸基础装填时间（秒）", "projectiles", "base_reload_time", .1, 300, "", ""),
    "missile_damage": ("远程普通伤害", "projectiles", "damage", 0, 10000, "missile_damage_mod_add", "delta"),
    "missile_ap": ("远程破甲伤害", "projectiles", "ap_damage", 0, 10000, "missile_damage_ap_mod_add", "delta"),
}
RANGED = {"accuracy","spread","calibration_area","calibration_distance","primary_ammo","range","reload_time","missile_damage","missile_ap"}

# Label, native key / unit-set bonus / ability, limit, scope, suffix, preset, direction, game scope override.
EFFECTS = {
    "reload": ("远程装填技能", "reload", 1000, "unit", "点", 50, 1, ""),
    "anti_large_ranged": ("远程反大型加成", "damage_vs_large_entities", 1000, "unit", "点", 20, 1, ""),
    "anti_infantry_ranged": ("远程反步兵加成", "damage_vs_infantry", 1000, "unit", "点", 15, 1, ""),
    "penetration": ("精灵弩炮级穿透", "penetration", 1, "unit", "", 1, 1, ""),
    "braced": ("抵御所有冲锋", "wh_main_effect_attribute_enable_expert_charge_defence", 1, "unit", "", 1, 1, ""),
    "vigour": ("永不疲劳", "wh2_dlc10_effect_attribute_enable_perfect_vigour", 1, "unit", "", 1, 1, ""),
    "unbreakable": ("永不战败", "wh_main_effect_attribute_enable_unbreakable", 1, "army", "", 1, 1, ""),
    "psychology": ("免疫心理", "wh_main_effect_attribute_enable_immune_to_psychology", 1, "army", "", 1, 1, ""),
    "revive": ("重生（附阵亡成员复活）", "horrible_regeneration", 100, "unit", "%", 2, 1, ""),
    "ward": ("阶梯特保（初始 20%／75% 血量 40%／50% 血量 55%）", "ward", 1, "army", "", 1, 1, ""),
    "healing_cap": ("治疗上限加成", "wh3_dlc20_effect_healing_cap_modifier", 100000, "army", "%", 100000, 1, ""),
    "army_accuracy": ("所在军队射击精度加成", "wh3_main_effect_force_stat_accuracy", 1000, "army", "点", None, 1, ""),
    "replenish": ("所在军队补员速率", "wh_main_effect_force_all_campaign_replenishment_rate", 200, "army", "%", 70, 1, ""),
    "upkeep": ("所在军队维持费降低", "wh_main_effect_force_all_campaign_upkeep", 100, "army", "%", 50, -1, ""),
    "movement": ("所在军队战役移动距离", "wh_main_effect_force_all_campaign_movement_range", 1000, "army", "%", 300, 1, ""),
    "experience": ("所在军队领主与英雄经验", "wh3_main_effect_character_campaign_experience_mod", 5000, "army", "%", 600, 1, "force_to_character_own"),
    "magic_pool": ("魔法之风储量上限", "wh3_main_effect_winds_of_magic_pool_cap", 1500, "army", "点", 300, 1, ""),
    "magic_charge": ("奥术导体充能加成", "wh_main_character_abilities_arcane_conduit", 1000, "army", "%", 400, 1, "force_to_general_own_lord_text"),
    "global_recruit": ("全局招募时间缩短", "wh_dlc05_effect_building_global_recruitment_duration", 20, "faction", "回合", 9, -1, "faction_to_faction_own_unseen"),
    "build_cost": ("建筑成本降低", "wh_main_effect_building_construction_cost_mod_all", 100, "faction", "%", 60, -1, "faction_to_region_own_unseen"),
    "build_time": ("建筑时间缩短", "wh2_main_effect_building_construction_time_mod_all", 100, "faction", "%", 100, -1, "faction_to_region_own_unseen"),
    "growth": ("城镇发展", "wh_main_effect_province_growth_characters", 3000, "faction", "点", 300, 1, "faction_to_province_own_factionwide"),
    "horde_growth": ("游牧发展", "wh_main_effect_hordebuilding_growth_characters", 500, "faction", "点", 10, 1, "faction_to_force_own"),
    "research": ("科技研究速率", "wh_main_effect_technology_research_points", 5000, "faction", "%", 1000, 1, "faction_to_faction_own"),
    "diplomacy": ("非交战派系外交好感", "diplomacy", 100, "faction", "点", None, 1, ""),
}
RANGED_EFFECTS = {"reload","anti_large_ranged","anti_infantry_ranged","penetration"}
SET_STATS = {"reload","anti_large_ranged","anti_infantry_ranged"}
SET_ATTRIBUTES = {"braced":"charge_defense","vigour":"fatigue_immune"}
ATTRIBUTE_PRESET = {"armour":120,"melee_attack":60,"melee_defence":70,"melee_damage":50,"melee_ap":20,"run_speed":60}
PRESET_MULTIPLIERS = {"primary_ammo":20,"range":3,"missile_damage":2,"missile_ap":29/9}
