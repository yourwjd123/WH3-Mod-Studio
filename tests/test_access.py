"""Exercise exported records without a local game installation."""
from collections import defaultdict
import unittest

from engine import Catalog, SCHEMA, decode_table
from recruitment import compile_unit


def fixture():
    tables = defaultdict(dict)
    def add(table, **values):
        version = max(map(int, SCHEMA[table]))
        fields = SCHEMA[table][str(version)]
        row = {name: "" if "String" in kind else 0 for name, kind, _ in fields} | values
        key = tuple(row[k] for k,_,pk in fields if pk)
        tables[table][key[0] if len(key)==1 else key] = (version,row)
    add("main_units",unit="base",land_unit="land",in_encyclopedia=True)
    add("land_units",key="land",morale=50,attribute_group="old")
    add("unit_attributes",key="fatigue_immune")
    add("unit_attributes_groups",group_name="old")
    add("unit_attributes_to_groups_junctions",attribute="other",attribute_group="old")
    add("unit_variants",unit="land",variant="mesh")
    add("building_chains",key="settlement_major")
    add("building_levels",chain="settlement_major",level=3,level_name="city_3")
    add("building_units_allowed",key=1,unit="base",building="city_3")
    add("factions",key="first")
    add("factions",key="other")
    add("units_to_exclusive_faction_permissions",key="base",faction="first",allowed=True)
    cat = Catalog(tables,{}, {}, [],set(),"",{},False)
    cat.view = dict(units=[dict(id="base",land="land",character=False,values={"morale":50},data_editable=["morale"],
                                data_effects=["vigour"],editable=[],effects=[])],
                    factions=[dict(id="first"),dict(id="other")])
    return cat


class AccessTests(unittest.TestCase):
    def compile(self, **options):
        settings = dict(key="custom",template="base",title="测试",minimum=3,recruits=["first"]) | options
        files = compile_unit(fixture(),"test",settings,{"base":{"morale":80}},{"base":{"vigour":1}})
        self.scripts = [v for f,v in files.items() if f.endswith(".lua")]
        return {f.split("/")[1][:-7]:decode_table(f.split("/")[1][:-7],v)[1]
                for f,v in files.items() if f.startswith("db/")}

    def test_player(self):
        data = self.compile(recruitScope="player",recruits=[],aiPreference="high")
        self.assertFalse(data["building_units_allowed"][0]["faction"])
        self.assertIn(b"restrict_units_for_faction",self.scripts[0])
        self.assertNotIn("cdir_military_generator_unit_qualities",data)

    def test_combined(self):
        for stats in (True,False):
            for effects in ("none","native","all"):
                data = self.compile(recruitScope="combined",aiStats=stats,aiEffects=effects)
                player, ai = data["land_units"][0], data["land_units"][-1]
                self.assertEqual(player["morale"],80)
                self.assertNotEqual(player["attribute_group"],"old")
                self.assertEqual(ai["morale"],80 if stats else 50)
                self.assertEqual(ai["attribute_group"]=="old",effects=="none")
                self.assertEqual(len(data["main_units"]),len({r["unique_index"] for r in data["main_units"]}))

    def test_legacy(self):
        self.assertEqual(self.compile()["building_units_allowed"][0]["faction"],"first")
        self.assertFalse(self.scripts)
        for scope in ("combined","specified","invalid"):
            with self.assertRaises(ValueError):
                self.compile(recruitScope=scope,recruits=[])
