import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.check_apks import compare


class ApkTest(unittest.TestCase):
    def test_synthetic_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.apk", Path(tmp) / "b.apk"
            with ZipFile(a, "w") as z:
                z.writestr("classes.dex", "x")
                z.writestr("old", "x")
                z.writestr("META-INF/SAMPLE.RSA", "x")
            with ZipFile(b, "w") as z:
                z.writestr("classes.dex", "y")
                z.writestr("shared_prefs/demo.xml", "synthetic")
            self.assertEqual(compare(a, b), {
                "added": ["shared_prefs/demo.xml"], "removed": ["old"],
                "changed": ["classes.dex"], "possible_data_paths": ["shared_prefs/demo.xml"],
            })
