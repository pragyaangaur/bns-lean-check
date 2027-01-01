"""Integration tests: run the scripts on the whole Act and check what they write."""

import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "sources/bns_indiankanoon_149679501.html"
ACT, RULES = "data/bns.json", "data/bns_rules.json"


class PipelineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        for name in ("data", "sources", "lean/IndiaCode/Bns"):
            (self.dir / name).mkdir(parents=True)

    def copy(self, path):
        shutil.copy(ROOT / path, self.dir / path)

    def run_script(self, name, *args):
        subprocess.run([sys.executable, "-I", ROOT / "scripts" / name, *args],
                       cwd=self.dir, check=True, stdout=subprocess.DEVNULL)

    def assert_matches_repository(self, path):
        self.assertTrue((self.dir / path).read_bytes() == (ROOT / path).read_bytes(),
                        f"{path} is out of date. Run ./run_pilot.sh.")

    @unittest.skipUnless((ROOT / SOURCE).exists(), "the source page is not saved, see README.md")
    def test_act_is_up_to_date(self):
        self.copy(SOURCE)
        self.copy("data/bns_patches.json")
        self.run_script("parse_bns.py", SOURCE, ACT)
        self.assert_matches_repository(ACT)

    def test_rules_are_up_to_date(self):
        self.copy(ACT)
        self.run_script("extract_rules.py", ACT, RULES)
        self.run_script("gen_rules.py", ACT, RULES, "Bns")
        self.assert_matches_repository(RULES)
        self.assert_matches_repository("lean/IndiaCode/Bns/Rules.lean")

    def test_rules_match_the_gazette(self):
        """Compare with punishments read by hand from the Gazette PDF linked in README.md."""
        rules = defaultdict(list)
        for r in json.loads((ROOT / RULES).read_text(encoding="utf-8")):
            provision = r["section"] + "".join(f"({label})" for label in r["path"])
            rules[provision].append((r["min_months"], r["max_months"], r["fine_max"], r["life"]))

        gazette = defaultdict(list)
        with open(ROOT / "tests/gazette_punishments.csv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                numbers = [int(row[k]) if row[k] else None for k in ("min_months", "max_months", "max_fine")]
                gazette[row["provision"]].append((*numbers, row["life"] == "yes"))

        for provision, expected in gazette.items():
            with self.subTest(provision=provision):
                self.assertEqual(rules[provision], expected)


if __name__ == "__main__":
    unittest.main()
