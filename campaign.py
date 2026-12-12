"""Compile new, campaign-gated effect records. Never replace a vanilla key."""
from collections import defaultdict
import json
import math
from pathlib import Path
import struct
from uuid import NAMESPACE_URL, uuid5

from engine import SCHEMA, encode_string, encode_table
from rules import EFFECTS, FIELDS, RANGED_EFFECTS, SET_ATTRIBUTES, SET_STATS

BUNDLES = {"effects","effect_bundles","effect_bundles_to_effects_junctions"}
SETS = {"unit_sets","unit_set_to_unit_junctions"}
STATS = SETS | {"effect_bonus_value_ids_unit_sets"}
ATTRIBUTES = SETS | {"unit_set_unit_attribute_junctions","effect_bonus_value_unit_set_unit_attribute_junctions"}
ABILITIES = {"unit_abilities","unit_special_abilities","special_ability_phases",
             "special_ability_to_special_ability_phase_junctions"}
WEAPONS = {"missile_weapons","projectiles","unit_missile_weapon_junctions",
           "effect_bonus_value_missile_weapon_junctions"}
REGEN = "wh2_dlc17_unit_passive_horrible_regeneration"
WARD = "wh_main_unit_passive_regeneration"
PENETRATION = "wh3_main_effect_projectile_tmb_penetration_arrows"
CONDUIT = "wh_main_effect_ability_enable_arcane_conduit"


class Campaign:
    def __init__(self,catalog,stem):
        self.catalog = catalog
        self.namespace = "wh3studio_"+uuid5(NAMESPACE_URL,stem.lower()).hex[:18]
        self.records = defaultdict(list)
        self.overrides = set()
        self.units = {}
        self.recruitment = {}
        self.faction_always = {}
        self.grouped = defaultdict(dict)
        self.labels = {}
        self.ready = {table for table,rows in catalog.tables.items() if rows and table not in catalog.blocked}
        self.missile_ids = set(catalog.tables.get("unit_missile_weapon_junctions",{}))
        self.ability_ids = {row.get("unique_id") for row in catalog.rows("unit_special_abilities")}
        self.weapon_modes = defaultdict(list)
        for row in catalog.rows("missile_weapons_to_projectiles"):
            self.weapon_modes[row["missile_weapon"]].append(row["projectile"])
        self.land_links = defaultdict(int)
        for row in catalog.rows("main_units"):
            self.land_links[row["land_unit"]] += 1
        self.ability_phases = defaultdict(list)
        for row in catalog.rows("special_ability_to_special_ability_phase_junctions"):
            self.ability_phases[row["special_ability"]].append(row)

    def field_available(self,field,value):
        bonus,conversion = FIELDS[field][5:]
        return bool(bonus and BUNDLES|STATS <= self.ready and
                    (conversion!="percent" or value>0))

    def passive_ready(self,key):
        return ABILITIES <= self.ready and len(self.ability_phases[key]) == 1 and all(
            self.catalog.row(table,ref) for table,ref in (
                ("unit_abilities",key),("unit_special_abilities",key),
                ("special_ability_phases",self.ability_phases[key][0]["phase"])))

    def table_issue(self,tables):
        blocked = sorted(tables & self.catalog.blocked)
        if blocked:
            return "原版数据表版本无法读取 · " + "、".join(blocked)
        missing = sorted(tables-self.ready)
        return "未读取到原版数据表 · " + "、".join(missing) if missing else ""

    def penetration_type(self):
        return self.catalog.row("projectiles","wh2_main_hef_eagle_claw_bolt").get("projectile_penetration")

    def penetration_issue(self,unit,direct=False):
        required = {"missile_weapons","projectiles","projectile_penetration_junctions"}
        required |= {"missile_weapons_to_projectiles"} if direct else WEAPONS|BUNDLES
        issue = self.table_issue(required)
        if issue:
            return issue
        refs = self.catalog.links(unit)
        projectile = self.catalog.row("projectiles",refs["projectiles"])
        penetration = self.penetration_type()
        target = self.catalog.row("projectile_penetration_junctions",penetration)
        if not target:
            return "当前版本找不到精灵弩炮主弹丸的穿透定义。"
        if not projectile:
            return "该单位没有可读取的主武器弹丸。"
        if self.land_links[refs["land_units"]] != 1:
            return "多个单位共用此底层战斗记录。"
        native = self.catalog.row("projectile_penetration_junctions",projectile.get("projectile_penetration"))
        sizes = {"very_small":0,"small":1,"medium":2,"large":3,"very_large":4,"":5}
        if projectile.get("projectile_penetration") and not native:
            return "当前版本找不到该主弹丸的原有穿透定义。"
        if native and (native["max_penetration"] == -1 or (
            native["max_penetration"] >= target["max_penetration"] and
            sizes.get(native["entity_size_cap"],-1) >= sizes.get(target["entity_size_cap"],6))):
            return "主弹丸已有同级或更强的穿透。"
        if (projectile.get("category") not in ("arrow","bow","musket","javelin","sling","axe","artillery")
            or projectile.get("shot_type") not in ("small_arm_default","small_arm_flaming","artillery_default")
            or projectile.get("projectile_number")!=1 or projectile.get("explosion_type")
            or projectile.get("is_spell") or projectile.get("homing_params")):
            return "此主弹丸使用散射、爆炸、追踪或其他未适配机制。"
        if not direct:
            if "missile_weapons_to_projectiles" in self.catalog.blocked:
                return self.table_issue({"missile_weapons_to_projectiles"})
            if set(self.weapon_modes[refs["missile_weapons"]])-{refs["projectiles"]}:
                return "主武器内置多个可切换弹种。可在游戏数据模式中单独修改默认弹丸。"
            if not self.catalog.row("effects",PENETRATION):
                return "没有找到原版的战役弹种切换效果。可使用游戏数据模式。"
        return ""

    def effect_available(self,key,unit):
        if not BUNDLES <= self.ready or key=="diplomacy":
            return False
        if key in RANGED_EFFECTS and not self.catalog.links(unit)["projectiles"]:
            return False
        if key in SET_STATS:
            return STATS <= self.ready
        if key in SET_ATTRIBUTES:
            return ATTRIBUTES <= self.ready and bool(self.catalog.row("effects",EFFECTS[key][1]))
        if key=="penetration":
            return not self.penetration_issue(unit)
        if key=="revive":
            return self.passive_ready(REGEN) and SETS|{"unit_set_unit_ability_junctions",
                   "effect_bonus_value_unit_set_unit_ability_junctions","special_ability_to_auto_deactivate_flags"} <= self.ready
        if key=="ward":
            return (self.passive_ready(WARD) and
                    {"special_ability_phase_stat_effects","special_ability_to_auto_deactivate_flags",
                     "effect_bonus_value_unit_ability_junctions"} <= self.ready)
        if key=="magic_charge":
            return (self.passive_ready(EFFECTS[key][1]) and
                    "effect_bonus_value_unit_ability_junctions" in self.ready and bool(self.catalog.row("effects",CONDUIT)))
        return bool(self.catalog.row("effects",EFFECTS[key][1]))

    def add(self,table,reference=None,*,override=False,**changes):
        sources = self.catalog.tables[table]
        if reference is None:
            reference = next(iter(sources))
        version,original = sources[reference]
        record = original | changes
        cols = SCHEMA[table][str(version)]
        if changes.keys()-original.keys():
            raise ValueError(f"{table} 的原版表版本缺少战役加成所需字段。")
        identity = tuple(record[col] for col,_,pk in cols if pk)
        identity = identity[0] if len(identity)==1 else identity
        if identity in sources and not override:
            raise ValueError(f"导出会覆盖原版记录，已停止：{table}/{identity}。")
        self.records[table,version].append(record)

    def key(self,role,unit=""):
        return self.namespace+"_"+role+"_"+uuid5(NAMESPACE_URL,unit).hex[:13]

    def effect(self,key,ref=None):
        self.add("effects",ref,effect=key,priority=0)

    def bundle(self,key,label,scope):
        self.add("effect_bundles",key=key,localised_title=label,localised_description=label,
                 bundle_target="faction" if scope=="faction" else "force",priority=0,ui_icon="accuracy_character.png",
                 is_global_effect=False,show_in_3d_space=False,owner_only=True)
        self.labels["effect_bundles_localised_title_"+key] = label
        self.labels["effect_bundles_localised_description_"+key] = label

    def link(self,bundle,effect,value,scope="force_to_force_own"):
        self.add("effect_bundles_to_effects_junctions",effect_bundle_key=bundle,effect_key=effect,
                 effect_scope=scope,value=value,advancement_stage="start_turn_completed")

    def unit_set(self,key,unit):
        self.add("unit_sets",key=key,use_unit_exp_level_range=False,min_unit_exp_level_inclusive=0,
                 max_unit_exp_level_inclusive=0,special_category="")
        self.add("unit_set_to_unit_junctions",unit_caste="",unit_category="",unit_class="",
                 unit_record=unit,unit_set=key,exclude=False)

    def stat(self,key,bundle,unit_set,bonus,value,scope="force_to_force_own"):
        self.effect(key)
        self.add("effect_bonus_value_ids_unit_sets",bonus_value_id=bonus,effect=key,unit_set=unit_set)
        self.link(bundle,key,value,scope)

    def numeric_id(self,key,occupied):
        trial = 1_600_000_000+uuid5(NAMESPACE_URL,key).int % 500_000_000
        while trial in occupied:
            trial += 1
        occupied.add(trial)
        return trial

    def penetration(self,key,unit,bundle):
        refs = self.catalog.links(unit)
        self.add("projectiles",refs["projectiles"],key=key,projectile_penetration=self.penetration_type())
        self.add("missile_weapons",refs["missile_weapons"],key=key,default_projectile=key)
        junction = self.numeric_id(key,self.missile_ids)
        self.add("unit_missile_weapon_junctions",id=junction,unit=refs["land_units"],missile_weapon=key,battle_entity_stats_override="")
        self.effect(key,PENETRATION)
        self.add("effect_bonus_value_missile_weapon_junctions",effect=key,bonus_value_id="enable",
                 missile_weapon_junction=junction)
        self.link(bundle,key,1)

    def passive(self,key,base,phase_changes,flag="",unit_set="",icon=None,hidden=True):
        self.effect(key,icon)
        self.add("unit_abilities",base,key=key,requires_effect_enabling=True,is_hidden_in_ui=hidden)
        self.add("unit_special_abilities",base,key=key,unique_id=self.numeric_id(key,self.ability_ids),
                 only_affect_owned_units=True)
        phase = self.ability_phases[base][0]
        junction = self.catalog.tables["special_ability_to_special_ability_phase_junctions"]
        reference = next(k for k,(_,row) in junction.items() if row is phase)
        self.add("special_ability_phases",phase["phase"],id=key,**phase_changes)
        self.add("special_ability_to_special_ability_phase_junctions",reference,special_ability=key,phase=key)
        if flag:
            self.add("special_ability_to_auto_deactivate_flags",deactivate_flag=flag,special_ability=key)
        if unit_set:
            self.add("unit_set_unit_ability_junctions",key=key,unit_ability=key,unit_set=unit_set)
            self.add("effect_bonus_value_unit_set_unit_ability_junctions",bonus_value_id="enable",effect=key,
                     unit_set_ability=key)
        else:
            self.add("effect_bonus_value_unit_ability_junctions",bonus_value_id="enable",effect=key,unit_ability=key)

    def unit_effect(self,field,value,unit,bundle,unit_set):
        key = self.key(field,unit)
        if field in SET_STATS:
            self.stat(key,bundle,unit_set,EFFECTS[field][1],value)
        elif field in SET_ATTRIBUTES:
            self.effect(key,EFFECTS[field][1])
            self.add("unit_set_unit_attribute_junctions",key=key,unit_attribute=SET_ATTRIBUTES[field],unit_set=unit_set)
            self.add("effect_bonus_value_unit_set_unit_attribute_junctions",bonus_value_id="enable",effect=key,
                     unit_set_attribute=key)
            if field=="braced":
                old = key+"_vs_large"
                self.add("unit_set_unit_attribute_junctions",key=old,unit_attribute="charge_defense_vs_large",unit_set=unit_set)
                self.add("effect_bonus_value_unit_set_unit_attribute_junctions",bonus_value_id="disable",effect=key,
                         unit_set_attribute=old)
            self.link(bundle,key,1)
        elif field=="penetration":
            self.penetration(key,unit,bundle)
        elif field=="revive":
            self.passive(key,REGEN,{"resurrect":True,"heal_amount":value/100},
                         "morale_is_broken_or_lower",unit_set,hidden=False)
            self.labels["unit_abilities_onscreen_name_"+key] = "重生"
            self.labels["unit_abilities_tooltip_text_"+key] = "恢复生命并复活本场战斗阵亡的成员。"
            self.link(bundle,key,1)

    def compile_unit(self,profile,attributes,effects):
        unit = profile["id"]
        if not isinstance(attributes,dict) or not attributes.keys()<=set(profile["editable"]):
            raise ValueError(f"存在无法限定为单人战役的单位属性：{unit}。")
        if not isinstance(effects,dict) or not effects.keys()<=set(profile["effects"]):
            raise ValueError(f"存在无法使用的加成：{unit}。")
        stats = {}
        for field,value in attributes.items():
            label,table,column,minimum,maximum,bonus,conversion = FIELDS[field]
            if type(value) not in (float,int) or not minimum<=value<=maximum:
                raise ValueError(f"{label} 须在 {minimum}–{maximum} 范围内。")
            original = profile["values"][field]
            if field not in ("range","run_speed") and value!=int(value):
                raise ValueError(f"{label} 必须为整数。")
            if value!=original:
                stats[field] = (bonus,(value/original-1)*100 if conversion=="percent" else value-original)
        if "recruitment_cost" in stats:
            bonus,value = stats.pop("recruitment_cost")
            key = self.key("recruitment_cost",unit)
            self.faction_always[key] = True
            self.bundle(key,"单位招募费用","faction")
            self.unit_set(key,unit)
            self.stat(key,key,key,bonus,value,"faction_to_faction_own")
        unit_effects = {}
        for field,value in effects.items():
            label,_,maximum,scope,*_ = EFFECTS[field]
            if type(value) not in (float,int) or not 0<=value<=maximum or not math.isfinite(value):
                raise ValueError(f"{label} 超出有效范围。")
            if maximum == 1 and value not in (0,1):
                raise ValueError(f"{label} 只支持开关。")
            if value:
                if scope=="unit":
                    unit_effects[field] = value
                else:
                    self.grouped[field][unit] = value
        if not stats and not unit_effects:
            return
        bundle = self.key("unit",unit)
        self.units[unit] = bundle
        self.bundle(bundle,profile["name"] or unit,"unit")
        if stats or unit_effects.keys()-{"penetration"}:
            self.unit_set(bundle,unit)
        for field,(bonus,value) in stats.items():
            self.stat(self.key(field,unit),bundle,bundle,bonus,value)
        for field,value in unit_effects.items():
            self.unit_effect(field,value,unit,bundle,bundle)

    def grouped_bundle(self,field,value,bundle):
        label,effect,_,scope,_,_,direction,placement = EFFECTS[field]
        self.bundle(bundle,label,scope)
        if field=="ward":
            # Always-on ward plus increments below the same thresholds as v0.12.
            for part,amount,flag in (("base",20,""),("75",20,"health_above_75%"),("50",15,"health_above_50%")):
                key = bundle+"_"+part
                self.passive(key,WARD,{"resurrect":False,"heal_amount":0,"hp_change_frequency":0,
                                     "affects_enemies":False,"phase_display":""},flag)
                self.add("special_ability_phase_stat_effects",phase=key,stat="stat_resistance_all",value=amount,how="add")
                self.link(bundle,key,1)
        elif field=="magic_charge":
            self.passive(bundle,effect,{"mana_regen_mod":value/100,"affects_enemies":False},icon=CONDUIT)
            self.link(bundle,bundle,1,placement)
        else:
            self.link(bundle,effect,direction*value,placement or "force_to_force_own")

    def build(self):
        if not self.records and not self.grouped:
            raise ValueError("没有可导出的单位改动。")
        grouped = {}
        for key,settings in self.grouped.items():
            bundles = {}
            for index,value in enumerate(sorted(set(settings.values()))):
                bundle = f"{self.namespace}_{key}_{index}"
                self.grouped_bundle(key,value,bundle)
                bundles[value] = bundle
            grouped[key] = {"values":settings,"bundles":bundles,"scope":EFFECTS[key][3]}
        files = {f"db/{table}_tables/{'!' if table in self.overrides else ''}{self.namespace}_{version}":encode_table(table,version,rows,self.namespace)
                 for (table,version),rows in self.records.items()}
        if self.units or self.grouped or self.faction_always or self.recruitment:
            files[f"script/campaign/mod/{self.namespace}.lua"] = campaign_script(
                self.namespace,self.units,grouped,self.faction_always,self.recruitment).encode()
        if self.labels:
            files[f"text/db/{self.namespace}.loc"] = b"\xff\xfeLOC\0"+struct.pack("<iI",1,len(self.labels))+b"".join(
                encode_string(key,True)+encode_string(value,True)+b"\1" for key,value in self.labels.items())
        return files


def campaign_script(namespace,units,grouped,faction_always=None,recruitment=None):
    def lua(value):
        if isinstance(value,bool):
            return "true" if value else "false"
        if isinstance(value,str):
            return json.dumps(value,ensure_ascii=True)
        if isinstance(value,(int,float)):
            return str(value)
        return "{"+",".join(f"[{lua(k)}]={lua(v)}" for k,v in value.items())+"}"
    template = Path(__file__).with_name("effects.lua").read_text(encoding="utf8")
    return (template.replace("@RECRUITMENT@",lua(recruitment or {})).replace("@NAMESPACE@",namespace).replace("@UNITS@",lua(units))
            .replace("@GROUPS@",lua(grouped)).replace("@FACTION_ALWAYS@",lua(faction_always or {})))
