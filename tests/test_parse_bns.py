"""Unit tests for scripts/parse_bns.py."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from parse_bns import find_refs, parse

# The markup of the Indian Kanoon page, with made-up words.
PAGE = """<div class="akn-akomaNtoso">
<section class="akn-section"><h3>1. First offence.</h3></section>
<span class="akn-p">Words of section 1.</span>
<span class="akn-p">Of the next group of offences</span>
<section class="akn-section"><h3>2. Second offence.</h3></section>
<span class="akn-p">Words of section 2.</span>
</div>"""


class ParseTest(unittest.TestCase):
    def test_sub_heading_is_not_part_of_the_section_above(self):
        with tempfile.TemporaryDirectory() as temp:
            page = Path(temp) / "sources" / "page.html"  # parse() looks for patches in ../data
            page.parent.mkdir()
            page.write_text(PAGE, encoding="utf-8")
            _, sections = parse(str(page))
        self.assertEqual([s["text"] for s in sections], ["Words of section 1.", "Words of section 2."])


class FindRefsTest(unittest.TestCase):
    def test_citation_ends_with_its_own_words(self):
        # Section 209 was stored as "sub-section (4) of that section pro".
        text = "under sub-section (4) of that section pronouncing him an offender"
        refs = find_refs({"num": "209", "provisions": [{"path": [], "text": text}]})
        self.assertEqual([r["raw"] for r in refs], ["sub-section (4) of that section"])


if __name__ == "__main__":
    unittest.main()
