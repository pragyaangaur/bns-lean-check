"""Restrict scoring to single targets readable from two explicit span forms."""

import re, json
from cases import cases, secs, sections

refs = [r for s in sections for r in s["refs"] if r["kind"] == "internal"]
assert len(refs) == len(cases) == 156
pure = set()
for i, (r, x) in enumerate(zip(cases, refs)):
    assert r["raw"] == x["raw"] and r["gold"] == ".".join(x["targets"][0]["path"])
    m = re.fullmatch(r"section ([0-9]+)", r["raw"])
    n = re.fullmatch(r"sub-section \(([0-9]+)\) of section ([0-9]+)", r["raw"])
    if m or n:
        guess = m[1] if m else n[2] + "." + n[1]
        assert guess == r["gold"] and len(x["targets"]) == 1
        pure.add(i)

assert len(pure) == 79
for group in [cases, [r for r, x in zip(cases, refs) if len(x["targets"]) == 1]]:
    print(
        len(group),
        "references",
        len({r["gold"] for r in group}),
        "distinct first targets",
    )


def parse(text):
    m = re.fullmatch(r"(?:section )?([1-9]\d*(?:\.[a-z0-9]+)*)\.?", text.strip())
    if m:
        return m[1]


def exists(y):
    if not y:
        return False
    n, *labels = y.split(".")
    return n in secs and (
        not labels or any(p[: len(labels)] == labels for p in secs[n]["paths"])
    )


rows = [json.loads(line) for line in open("cap.jsonl")]
assert len(rows) == 468 and all(r[0] == i and r[1] for i, r in enumerate(rows))
for name, arm in zip(
    ["span", "context", "simple"], [rows[:312:2], rows[1:312:2], rows[312:]]
):

    resolved = [(i, parse(arm[i][3])) for i in sorted(pure) if exists(parse(arm[i][3]))]
    print(
        name,
        len(resolved),
        "resolved",
        sum(y != cases[i]["gold"] for i, y in resolved),
        "different",
    )
