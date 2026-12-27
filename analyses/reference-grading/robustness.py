"""Run after cap.py or with the saved cap.jsonl. No model loading is needed."""

import re, json
from cases import cases, secs, sections

refs = [r for s in sections for r in s["refs"] if r["kind"] == "internal"]
assert len(refs) == len(cases) == 156
print(
    "first targets using resolver fallback",
    sum(".".join(r["targets"][0]["path"]) != c["gold"] for r, c in zip(refs, cases)),
)


def hidden(c):
    sec, *labels = c["gold"].split(".")
    outside = sec != c["source"].split(".")[0] and sec not in re.findall(
        r"[0-9]+", c["raw"]
    )
    parent = any(
        q.isdigit() and q not in re.findall(r"[0-9]+", c["raw"]) for q in labels[:-1]
    )
    return outside, parent


print(
    "absent external section, absent numeric parent",
    *[sum(hidden(c)[i] for c in cases) for i in (0, 1)],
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
    print(
        name, "changed parsed predictions", sum(parse(r[3]) != parse(r[4]) for r in arm)
    )
    for cap, j in [(14, 3), (32, 4)]:
        for subgroup in ["all", "visible", "bare"]:
            group = [
                (c, parse(r[j]))
                for c, r in zip(cases, arm)
                if subgroup == "all"
                or (subgroup == "visible" and not any(hidden(c)))
                or (subgroup == "bare" and c["literal"])
            ]
            print(
                name,
                cap,
                subgroup,
                "total parsed exact wrong-resolved",
                len(group),
                sum(y is not None for _, y in group),
                sum(y == c["gold"] for c, y in group),
                sum(exists(y) and y != c["gold"] for c, y in group),
            )

# A more conservative exclusion removes every target deeper than two levels.
safe = [
    i for i, c in enumerate(cases) if not hidden(c)[0] and c["gold"].count(".") <= 1
]
print("exclude all deeper targets and absent external section", len(safe))
for name, arm in zip(
    ["span", "context", "simple"], [rows[:312:2], rows[1:312:2], rows[312:]]
):
    ys = [(cases[i]["gold"], parse(arm[i][3])) for i in safe]
    print(
        name,
        "exact and wrong-resolved",
        sum(y == gold for gold, y in ys),
        sum(exists(y) and y != gold for gold, y in ys),
    )
