from cases import cases, re, json

rows = list(map(json.loads, open("cap.jsonl")))
assert len(rows) == 468 and all(r[0] == i and r[1] for i, r in enumerate(rows))


def score(t):
    m = re.fullmatch(r"(?:section )?([1-9]\d*(?:\.[a-z0-9]+)*)\.?", t.strip())
    return m and m[1]


for name, arm in zip(
    ["span", "context", "simple"], [rows[:312:2], rows[1:312:2], rows[312:]]
):
    print(
        name,
        "reached14",
        sum(r[2] >= 14 for r in arm),
        "reached32",
        sum(r[2] >= 32 for r in arm),
    )
    for j in [3, 4]:
        print(
            j,
            sum(bool(score(r[j])) for r in arm),
            sum(score(r[j]) == c["gold"] for r, c in zip(arm, cases)),
        )
