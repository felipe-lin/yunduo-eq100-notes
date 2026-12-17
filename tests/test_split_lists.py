import tempfile
import unittest
from pathlib import Path

from tools.split_lists import SIDES, edit, read_list, validate


class SplitListTest(unittest.TestCase):
    def setUp(self):
        self.original = [dict(name="样例", packageName="org.example.one",
                              launchActivity="org.example.one.Start", extra=True)]

    def test_file_mapping(self):
        self.assertEqual(SIDES, dict(left="host_screen_apps.json", right="guest_screen_apps.json"))

    def test_round_trip(self):
        added = edit(self.original, "add", "org.example.two", "测试", "org.example.two.Entry")
        self.assertEqual(len(self.original), 1)
        self.assertTrue(added[0]["extra"])
        self.assertEqual(edit(added, "remove", "org.example.two"), self.original)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            edit(self.original, "add", "org.example.one", "改名", "org.example.one.Other")

    def test_partial_and_last_entry(self):
        for package in ("org.example", "org.example.one"):
            with self.assertRaises(ValueError):
                edit(self.original, "remove", package)

    def test_invalid_rows(self):
        for rows in (None, [], [{}], [dict(self.original[0], launchActivity=".Main")]):
            with self.assertRaises(ValueError):
                validate(rows)

    def test_repeated_field(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / SIDES["left"]
            path.write_text('[{"name":"a","name":"b"}]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "重复字段"):
                read_list(path)
