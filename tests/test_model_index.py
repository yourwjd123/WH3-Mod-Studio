"""Minimal independent PFH5 resources for lazy model lookup tests."""
import lzma
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from engine import encode_table, load_game, SCHEMA
from model_index import describe_unit, summary


def db(name, **values):
    version = max(map(int,SCHEMA[name]))
    row = {n: "" if "String" in k else 0 for n,k,_ in SCHEMA[name][str(version)]}
    assert not (values.keys()-row.keys())
    return encode_table(name,version,[row|values],"sample")


def package(entries, compressed_tables=()):
    index, body = bytearray(), bytearray()
    for path, data in entries.items():
        compressed = path.endswith(".rigid_model_v2") or path in compressed_tables
        if compressed:
            frame = lzma.compress(data,format=lzma.FORMAT_ALONE)
            data = struct.pack("<I",len(data)) + frame[:5] + frame[13:]
        index += struct.pack("<IB",len(data),compressed)+path.encode()+b"\0"
        body += data
    return struct.pack("<4s6I",b"PFH5",1,0,0,len(entries),len(index),0)+index+body


class ModelIndexTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.files = {
            "db/main_units_tables/data":db("main_units",unit="unit",land_unit="land",in_encyclopedia=True),
            "db/land_units_tables/data":db("land_units",key="land",man_animation="archer"),
            "db/unit_variants_tables/data":db("unit_variants",unit="land",variant="v"),
            "db/variants_tables/data":db("variants",variant_name="v",variant_filename="sample"),
            "db/battle_animations_table_tables/data":db("battle_animations_table",key="archer",skeleton="humanoid01b"),
            "variantmeshes/variantmeshdefinitions/sample.variantmeshdefinition":
                b'<VARIANT_MESH><SLOT name="head"><VARIANT_MESH model="Wh3\\Body.wsmodel"/></SLOT></VARIANT_MESH>',
            "wh3/body.wsmodel":b"<model><geometry>wh3/body.rigid_model_v2</geometry></model>",
            "wh3/body.rigid_model_v2":struct.pack("<4sII128s",b"RMV2",7,4,b"humanoid01b")
        }

    def load(self, compressed_tables=()):
        (self.root/"data.pack").write_bytes(package(self.files, compressed_tables))
        catalog = load_game(self.root, "zh")
        return catalog, catalog.describe()["units"][0]

    def test_skeleton(self):
        catalog, unit = self.load()
        report = describe_unit(catalog, unit)
        self.assertEqual(report["models"],["wh3/body.rigid_model_v2"])
        self.assertEqual(report["skeletons"],["humanoid01b"])
        self.assertEqual(report["animationSkeleton"],"humanoid01b")
        self.assertEqual(report["warnings"],[])
        self.assertIn("head","".join(report["lines"]))
        self.assertIn("RMV2 1","".join(summary(catalog)))

    def test_bad_header(self):
        self.files["wh3/body.rigid_model_v2"]=b"broken"
        catalog,unit = self.load()
        self.assertFalse(catalog.warnings)
        report = describe_unit(catalog,unit)
        self.assertTrue(report["warnings"])
        self.assertEqual(report["skeletons"],[])

    def test_recursion_and_missing_mesh(self):
        self.files["wh3/body.wsmodel"]=b'<model><geometry>wh3/body.wsmodel</geometry><geometry>missing.rigid_model_v2</geometry></model>'
        catalog, unit = self.load()
        self.assertIn("missing.rigid_model_v2","".join(describe_unit(catalog,unit)["warnings"]))

    def test_optional_metadata_absent(self):
        for name in ("variants", "battle_animations_table"):
            del self.files["db/"+name+"_tables/data"]
        catalog, unit = self.load()
        report = describe_unit(catalog,unit)
        self.assertEqual(report["animation"],"archer")
        self.assertFalse(report["animationSkeleton"])
        self.assertFalse(report["models"])
        self.assertIn("未验证","".join(report["lines"]))

    def test_optional_table_codec_does_not_block_catalog(self):
        extras = ["db/variants_tables/data","db/battle_animations_table_tables/data"]
        with patch("engine.unpack_member", side_effect=ImportError("codec")):
            catalog, unit = self.load(extras)
        self.assertEqual(catalog.blocked, {"variants","battle_animations_table"})
        self.assertEqual(len(catalog.warnings), 2)
        self.assertIn("解压失败","".join(catalog.warnings))
        self.assertEqual(unit["id"], "unit")
        self.assertEqual(describe_unit(catalog,unit)["variants"], ["v"])
        self.assertIn("RMV2 1","".join(summary(catalog)))

    def test_required_table_codec_still_stops_load(self):
        with patch("engine.unpack_member", side_effect=ImportError("codec")):
            with self.assertRaisesRegex(ValueError, "codec"):
                self.load(["db/main_units_tables/data"])
