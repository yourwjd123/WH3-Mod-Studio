"""Compile explicitly selected game-data edits alongside campaign-only effects."""
import math

from campaign import Campaign
from engine import SCHEMA
from rules import FIELDS, SET_ATTRIBUTES

TRAIT_TABLES = {"unit_attributes","unit_attributes_groups","unit_attributes_to_groups_junctions"}
DATA_EFFECTS = {*SET_ATTRIBUTES,"penetration"}


class GameData(Campaign):
    def __init__(self,catalog,stem):
        super().__init__(catalog,stem)
        self.group_attributes = {}
        for item in catalog.rows("unit_attributes_to_groups_junctions"):
            self.group_attributes.setdefault(item["attribute_group"],set()).add(item["attribute"])

    def field_issue(self,field,unit):
        refs = self.catalog.links(unit)
        _,table,column,*_ = FIELDS[field]
        if table != "main_units" and self.land_links[refs["land_units"]] != 1:
            return "多个单位共用此底层战斗记录。"
        if field=="num_men" and self.catalog.row("main_units",unit).get("caste") in ("hero","lord"):
            return "英雄与领主的编制由其角色记录决定。"
        if field=="armour" and isinstance(self.catalog.row(table,refs[table]).get(column),str):
            return self.table_issue({"unit_armour_types"})
        if table=="projectiles":
            return self.table_issue({"missile_weapons_to_projectiles"})
        return ""

    def data_effect_issue(self,field,unit):
        if field=="penetration":
            return self.penetration_issue(unit,direct=True)
        issue = self.table_issue(TRAIT_TABLES)
        if issue:
            return issue
        refs = self.catalog.links(unit)
        if self.land_links[refs["land_units"]] != 1:
            return "多个单位共用此底层战斗记录。"
        land = self.catalog.row("land_units",refs["land_units"])
        attribute = SET_ATTRIBUTES[field]
        if not self.catalog.row("unit_attributes",attribute):
            return "当前游戏版本没有此原版战斗特性。"
        if attribute in self.group_attributes.get(land.get("attribute_group"),set()):
            return "此单位的原版特性已包含该效果。"
        if land.get("attribute_group") is None:
            return "当前版本没有可编辑的单位战斗特性组。"
        return ""

    def compile_unit(self,profile,attributes,effects):
        unit = profile["id"]
        if not isinstance(attributes,dict) or not attributes.keys()<=set(profile["data_editable"]):
            raise ValueError(f"存在无法写入原版数据的单位属性：{unit}。")
        if not isinstance(effects,dict) or not effects.keys()<=set(profile["data_effects"]):
            raise ValueError(f"存在无法使用的加成：{unit}。")
        self.data_unit(profile,attributes,{field:value for field,value in effects.items() if field in DATA_EFFECTS})
        super().compile_unit(profile,{}, {field:value for field,value in effects.items() if field not in DATA_EFFECTS})

    def data_unit(self,profile,attributes,effects,*,new_unit=None):
        unit = profile["id"]
        refs = self.catalog.links(unit)
        changes = {}
        for field,value in attributes.items():
            label,table,column,minimum,maximum,*_ = FIELDS[field]
            if type(value) not in (int,float) or not minimum<=value<=maximum or not math.isfinite(value):
                raise ValueError(f"{label} 须在 {minimum}–{maximum} 范围内。")
            version,original = self.catalog.tables[table][refs[table]]
            kind = next(kind for col,kind,_ in SCHEMA[table][str(version)] if col==column)
            if field=="armour" or kind.startswith("I"):
                if value!=int(value):
                    raise ValueError(f"{label} 必须为整数。")
                value = int(value)
            if value == profile["values"][field]:
                continue
            if field=="armour" and isinstance(original[column],str):
                armour_key = self.key("armour",new_unit or unit)
                self.add("unit_armour_types",original[column],key=armour_key,armour_value=value)
                value = armour_key
            if field=="run_speed":
                value /= 10
            changes.setdefault(table,{})[column] = value

        for field,value in effects.items():
            if type(value) is not int or value not in (0,1):
                raise ValueError(f"{field} 只支持开关。")
        if effects.get("penetration"):
            changes.setdefault("projectiles",{})["projectile_penetration"] = self.penetration_type()
        traits = {SET_ATTRIBUTES[field] for field in SET_ATTRIBUTES if effects.get(field)}
        if traits:
            land = self.catalog.row("land_units",refs["land_units"])
            traits.update(self.group_attributes.get(land.get("attribute_group"),set()))
            if effects.get("braced"):
                traits.discard("charge_defense_vs_large")
            group = self.key("traits",new_unit or unit)
            self.add("unit_attributes_groups",group_name=group)
            for trait in sorted(traits):
                self.add("unit_attributes_to_groups_junctions",attribute=trait,attribute_group=group)
            changes.setdefault("land_units",{})["attribute_group"] = group

        for table,parent,column in (
            ("projectiles","missile_weapons","default_projectile"),
            ("missile_weapons","land_units","primary_missile_weapon"),
            ("melee_weapons","land_units","primary_melee_weapon"),
            ("battle_entities","land_units","man_entity"),
        ):
            if table not in changes:
                continue
            key = self.key(table,new_unit or unit)
            self.add(table,refs[table],key=key,**changes.pop(table))
            changes.setdefault(parent,{})[column] = key
            if table=="missile_weapons":
                for projectile in sorted(self.weapon_modes[refs[table]]):
                    if projectile == refs["projectiles"]:
                        new_projectile = self.key("projectiles",new_unit or unit)
                    else:
                        new_projectile = projectile
                    self.add("missile_weapons_to_projectiles",(refs[table],projectile),missile_weapon=key,
                             projectile=new_projectile)

        if new_unit:
            land = changes.pop("land_units", {})
            main = changes.pop("main_units", {})
            original = self.catalog.row("main_units", unit)
            if "unique_index" in original:
                occupied = {row.get("unique_index") for row in self.catalog.rows("main_units")}
                occupied.update(row["unique_index"] for (table,_),rows in self.records.items()
                                if table == "main_units" for row in rows)
                main["unique_index"] = self.numeric_id(new_unit, occupied)
            if "additional_building_requirement" in original:
                main["additional_building_requirement"] = None
            self.add("land_units", refs["land_units"], key=new_unit, **land)
            self.add("main_units", unit, unit=new_unit, land_unit=new_unit, **main)

        for table,patch in changes.items():
            self.overrides.add(table)
            self.add(table,refs[table],override=True,**patch)
