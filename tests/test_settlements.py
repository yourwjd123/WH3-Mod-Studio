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
