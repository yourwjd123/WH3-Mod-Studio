"""Binary fixtures written independently of schema.json and the studio encoder."""
import struct
import unittest

from engine import decode_table


def text(value):
    data = value.encode("utf8")
    return struct.pack("<H", len(data)) + data


def table(version, *rows):
    return bytes.fromhex("fcfdfeff") + struct.pack("<iBI", version, 1, len(rows)) + b"".join(rows)


def chain(version, name, removable=False, foreign=False):
    row = text(name) + bytes(3) + b"\x01" + (b"\x01" if version <= 6 else b"") + text("root") + bytes(5)
    if version >= 6:
        row += b"\0"
    if version >= 9:
        row += bytes([removable])
    if version >= 10:
        row += bytes([foreign])
    return row


def settlement(name, primary):
    return text(name) + struct.pack("<i5xiqB", 1, 100, 2, 1) + text(primary) + bytes(7)


class SettlementTests(unittest.TestCase):
    def test_chains(self):
        for v in (5, 6, 9, 10):
            with self.subTest(version=v):
                raw = table(v, chain(v, "normal"), chain(v, "foreign", True, True))
                _, rows = decode_table("building_chains", raw)
                self.assertEqual([r["key"] for r in rows], ["normal", "foreign"])
                if v >= 9:
                    self.assertTrue(rows[1]["can_be_dismantled"])
                if v == 10:
                    self.assertTrue(rows[1]["is_foreign_slot_chain"])
                with self.assertRaises(ValueError):
                    decode_table("building_chains", raw[:-1])

    def test_primary(self):
        raw = table(6, settlement("city", "core_1"), settlement("town", "minor_1"))
        _, rows = decode_table("start_pos_settlements", raw)
        self.assertEqual([r["primary_building"] for r in rows], ["core_1", "minor_1"])

    def test_unknown_version(self):
        with self.assertRaisesRegex(ValueError, "v999"):
            decode_table("building_chains", table(999))

    def test_no_startpos(self):
        from types import SimpleNamespace
        from recruitment import settlement_buildings
        names = ["wh_main_emp_settlement_major", "capital", "barracks", "foreign", "horde"]
        tables = {
            "building_chains": [dict(key=name, can_be_dismantled=name in ("wh_main_emp_settlement_major", "barracks"),
                                     is_foreign_slot_chain=name=="foreign",
                                     optional_required_horde_commander="agent" if name=="horde" else "")
                                for name in names],
            "campaign_building_chain_slot_unlocks": [
                dict(building_chain=name, active_slot_count=2) for name in ("capital","foreign","horde")],
            "building_levels": {name:(3,dict(level_name=name+"_3",chain=name,level=3)) for name in names}
        }
        catalog = SimpleNamespace(tables=tables,rows=lambda t: tables.get(t,[]))
        self.assertEqual(settlement_buildings(catalog,3),["capital_3","wh_main_emp_settlement_major_3"])
        self.assertFalse(settlement_buildings(catalog,4))
