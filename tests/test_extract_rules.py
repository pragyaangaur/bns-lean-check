"""Unit tests for scripts/extract_rules.py.

The sentences are short made-up examples. Each has the form of the section named beside it.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from extract_rules import parse_clause, punishments

TWO = "with imprisonment for a term which may extend to two years"
FIVE = "with imprisonment for a term which may extend to five years"


def max_years(text, listed=False):
    """The maximum term of each punishment found in the text."""
    rules = [parse_clause(t) for t in punishments(text, listed)]
    return [r["max_months"] and r["max_months"] // 12 for r in rules]


class PunishmentsTest(unittest.TestCase):
    def test_each_punishment_is_found(self):
        cases = {
            "106(1)": f"shall be punished {TWO}; and if hurt is caused, he shall be punished {FIVE}.",
            "77": f"shall be punished on first conviction {TWO}, and be punished on a second conviction, {FIVE}.",
            "105": f"shall be punished {TWO}, if the act is rash; or {FIVE}, if it is intended.",
            "192": f"shall be punished {TWO}; and if the offence be not committed, {FIVE}.",
            "295": f"shall be punished {TWO}, and, in the event of a second conviction, {FIVE}.",
            "303(2)": f"shall be punished {TWO} and in case of second conviction, he shall be punished {FIVE}.",
            "309(4)": f"shall be punished {TWO}; and, if at night, the imprisonment may be extended to five years.",
            "55": f"shall be punished {TWO}; and if hurt is caused, shall be liable to {FIVE[5:]}.",
        }
        for section, text in cases.items():
            with self.subTest(section=section):
                self.assertEqual(max_years(text), [2, 5])

    def test_alternatives_are_one_punishment(self):
        self.assertEqual(max_years(f"shall be punished with imprisonment for life, or {FIVE}, or with fine."), [5])

    def test_condition_belongs_to_the_next_punishment(self):
        text = f"shall be punished {TWO}; and if hurt is caused, shall be punished {FIVE}."
        self.assertEqual(punishments(text, listed=False),
                         [f"shall be punished {TWO}", f"shall be punished {FIVE}"])

    def test_introduction_to_a_list_is_not_a_punishment(self):
        self.assertEqual(max_years("Whoever does so shall be punished,-"), [])


class ListedClauseTest(unittest.TestCase):
    """Clauses below "shall be punished,-", as in section 259."""

    TEXT = f"(a) {TWO}, if the person was charged with an offence punishable {FIVE}."

    def test_only_the_term_before_the_condition_counts(self):
        self.assertEqual(max_years(self.TEXT, listed=True), [2])

    def test_needs_the_words_above(self):
        self.assertEqual(max_years(self.TEXT, listed=False), [])


class FineTest(unittest.TestCase):
    def test_kinds_of_fine(self):
        cases = {"and also with fine": "mandatory", "and with fine": "mandatory", "or with fine": "optional"}
        for words, fine in cases.items():
            with self.subTest(words):
                self.assertEqual(parse_clause(f"shall be punished {TWO}, {words}")["fine"], fine)


if __name__ == "__main__":
    unittest.main()
