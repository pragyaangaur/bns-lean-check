import re, json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "scripts"))
from gen_lean import resolve

sections = json.load(open(Path(__file__).resolve().parents[2] / "data/bns.json"))[
    "sections"
]
secs = {s["num"]: dict(paths=[p["path"] for p in s["provisions"]]) for s in sections}
cases = []
for s in sections:
    for r in s["refs"]:
        if r["kind"] != "internal":
            continue
        ok, n, p = resolve(secs, r["targets"][0])
        assert ok
        gold = ".".join([n] + p)
        text = s["provisions"][r["prov"]]["text"]
        assert r["raw"] in text
        near = str(int(n) % 358 + 1)
        alt = ".".join([n] + p[:-1]) if p else near
        literal = re.fullmatch("section ([0-9]+)", r["raw"])
        if literal:
            assert gold == literal[1]
        cases.append(
            dict(
                source=".".join(r["from"]),
                raw=r["raw"],
                text=text,
                gold=gold,
                alt=alt,
                literal=bool(literal),
            )
        )
