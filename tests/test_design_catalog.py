"""Exercise classification with named fields, independent of binary pack schemas."""
import unittest

from design_catalog import classify, diagnostics
from engine import Catalog


class DesignCatalogTests(unittest.TestCase):
    def setUp(self):
        self.unit = {"id":"sample", "land":"fighter", "name":"Unknown", "values":{"armour":80}}
        self.main = {"land_unit":"fighter", "caste":"missile_infantry", "tier":3}
        self.land = {
            "primary_melee_weapon":"sword", "primary_missile_weapon":"m1", "man_entity":"man",
            "man_animation":"archer", "melee_attack":32, "melee_defence":35, "can_skirmish":True,
            "shield":"none", "selection_vo":"voice_key",
        }
        rows = {
            "main_units":{"sample":self.main},
            "land_units":{"fighter":self.land},
            "melee_weapons":{"sword":{"bonus_v_infantry":15}},
            "battle_entities":{"man":{"fly_speed":0}, "steed":{"fly_speed":10}},
            "mounts":{"pegasus":{"entity":"steed", "animation":"horse"}},
            "battle_animations_table":{"archer":{"skeleton":"humanoid01b"}},
            "missile_weapons":{"m1":{"audio_type":"bow", "default_projectile":"arrow"}},
            "projectiles":{"arrow":{"is_magical":True, "ignition_amount":1, "damage":10, "ap_damage":15}},
        }
        self.catalog = Catalog({k:{key:(0,row) for key,row in t.items()} for k,t in rows.items()},
                               {},{},[],set(),"",{},False)

    def tags(self):
        return set(classify(self.catalog,self.unit)["tags"])

    def test_abilities_and_locale(self):
        result = classify(self.catalog,self.unit)
        self.assertTrue({"infantry","humanoid","melee","ranged","hybrid","magic","fire",
                         "ap","anti_infantry","sword","bow","heavy_armour","skirmish","elite"} <= self.tags())
        self.assertFalse({"shield","flying","anti_large","crossbow","cavalry","monster"} & self.tags())
        self.assertEqual(result["facts"]["骨骼"],"humanoid01b")
        self.assertEqual(result["facts"]["语音"],"voice_key")
        self.assertEqual(result,classify(self.catalog,self.unit | {"name":"战马"}))

    def test_mount_and_specific_weapon(self):
        self.main["caste"] = "missile_cavalry"
        self.land.update(mount="pegasus",primary_melee_weapon="great_sword",melee_attack=12)
        self.catalog.row("missile_weapons","m1")["audio_type"] = "crossbow"
        self.assertTrue({"winged","cavalry","flying","crossbow","greatsword"} <= self.tags())
        self.assertFalse({"bow","sword","infantry","hybrid"} & self.tags())

    def test_special_categories(self):
        for key,expected in (("monstrous_infantry","monstrous_infantry"),("war_machine","artillery"),
                             ("swarm","swarm"),("chariot","chariot"),("monster","monster")):
            self.main["caste"] = key
            self.assertIn(expected,self.tags())

    def test_blocked_tables_and_missing_fields(self):
        self.catalog.blocked.update(("projectiles","battle_animations_table"))
        self.assertFalse({"ap","magic","fire"} & self.tags())
        self.assertNotIn("骨骼",classify(self.catalog,self.unit)["facts"])
        self.land.clear()
        self.main.clear()
        self.assertEqual(classify(self.catalog,{"id":"x"}),{"tags":[],"facts":{}})
        report = "\n".join(diagnostics(self.catalog,[{"id":"x"},{"id":"lord_id","character":True}]))
        self.assertIn("未识别单位形态 · 1 个",report)
        self.assertIn("示例　x",report)
        self.assertNotIn("lord_id",report)

    def test_non_troops(self):
        for key in ("hero","lord"):
            self.main["caste"] = key
            self.assertFalse(self.tags())
        self.main.update(caste="infantry", is_naval=True)
        self.assertFalse(self.tags())

    def test_diagnostics(self):
        self.unit["design"] = classify(self.catalog,self.unit)
        report = "\n".join(diagnostics(self.catalog,[self.unit]))
        self.assertIn("步兵 1",report)
        for s in ("sword","m1","man","archer","humanoid01b"):
            self.assertIn(s+" ×1",report)
