"""Offline, retrospective choice control. Run inside the replay directory."""

from collections import defaultdict, Counter
from pathlib import Path
import json, re, sys
from cases import cases, sections, secs, resolve

refs = [r for s in sections for r in s["refs"] if r["kind"] == "internal"]
assert len(cases) == len(refs) == 156
pairs = []
for depth in range(3):
    remaining = defaultdict(list)
    for i, (c, r) in enumerate(zip(cases, refs)):
        if len(r["targets"]) == 1 and c["gold"].count(".") == depth:
            remaining[c["gold"]].append(i)
    while len(remaining) >= 2:
        keys = sorted(remaining, key=lambda k: (-len(remaining[k]), k))[:2]
        pairs.append(tuple(remaining[k].pop(0) for k in keys))
        for k in keys:
            if not remaining[k]:
                del remaining[k]
    assert sum(map(len, remaining.values())) == 1
assert len(pairs) == 58 and len(set(sum(pairs, ()))) == 116
stimuli = []
for i, j in pairs:
    for u, v in [(i, j), (j, i)]:
        c = cases[u]
        for a, b in [(c["gold"], cases[v]["gold"]), (cases[v]["gold"], c["gold"])]:
            stimuli.append(f"""Identify the first target of the marked reference. Paths use section.subsection.clause. Keep all labels of the target. Choose A or B.
Source: {c["source"]}
Text: {c["text"]}
Marked reference: {c["raw"]}
A: {a}
B: {b}
Answer with a single letter.""")
if "--run" in sys.argv:
    import torch, transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(4)
    model = "Qwen/Qwen2.5-0.5B-Instruct"
    print(model, torch.__version__, transformers.__version__, flush=True)
    tok = AutoTokenizer.from_pretrained(
        model,
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        padding_side="left",
        local_files_only=True,
    )
    m = AutoModelForCausalLM.from_pretrained(
        model,
        revision="7ae557604adf67be50417f59c2c2f167def9a775",
        dtype=torch.float32,
        local_files_only=True,
    ).eval()
    rows = [
        tok.apply_chat_template(
            [dict(role="user", content=p)], tokenize=False, add_generation_prompt=True
        )
        for p in stimuli
    ]
    ids = [tok.encode(l, add_special_tokens=False)[0] for l in "AB"]
    with open("balanced.jsonl", "w") as f:
        for i in range(0, len(rows), 4):
            x = tok(rows[i : i + 4], padding=True, return_tensors="pt")
            with torch.inference_mode():
                y = m(**x, logits_to_keep=1, use_cache=False).logits[:, 0, ids]
            for a in y.tolist():
                print(json.dumps(a), file=f, flush=True)


def accept(c, q):
    a = re.search(r"(?<!-)\bsections? (\d+)\b", c["raw"])
    if a and q.split(".")[0] != a[1]:
        return False
    if c["literal"]:
        return "." not in q
    b = re.match(r"(?:sub-sections?|clauses?) \((\w+)\)", c["raw"])
    return not b or q.split(".")[-1] == b[1]


pool = sorted({c["gold"] for c in cases})
assert len(pool) == 102
counts = Counter()
for c, r in zip(cases, refs):
    others = set()
    for target in r["targets"][1:]:
        ok, n, p = resolve(secs, target)
        if ok:
            others.add(".".join([n] + p))
    for q in pool:
        key = (
            "canonical"
            if q == c["gold"]
            else "also named"
            if q in others
            else "bare"
            if c["literal"]
            else "other"
        )
        counts[key, accept(c, q)] += 1
print(counts, flush=True)
if Path("balanced.jsonl").exists():
    m = [a - b for a, b in map(json.loads, open("balanced.jsonl"))]
    assert len(m) == len(stimuli) and min(map(abs, m)) > 0
    print("A wins, smallest margin", sum(x > 0 for x in m), min(m))
    for k in [None, 0, 1, 2]:
        ids = [
            i
            for i, p in enumerate(pairs)
            if k is None or cases[p[0]]["gold"].count(".") == k
        ]
        d = [[m[4 * i + j] - m[4 * i + j + 1] for j in [0, 2]] for i in ids]
        print(
            "depth",
            k,
            len(ids),
            "correct",
            sum(x > 0 for z in d for x in z),
            "ties",
            sum(x == 0 for z in d for x in z),
            "pair wins",
            Counter(sum(x > 0 for x in z) for z in d),
        )

print("one-sided accept vs both")
print(
    Counter(
        (accept(cases[u], cases[u]["gold"]), accept(cases[u], cases[v]["gold"]))
        for i, j in pairs
        for u, v in [(i, j), (j, i)]
    )
)
print(
    "same last label in reciprocal pairs",
    sum(
        cases[i]["gold"].split(".")[-1] == cases[j]["gold"].split(".")[-1]
        for i, j in pairs
    ),
)
print(
    "same source section in reciprocal pairs",
    sum(
        cases[i]["source"].split(".")[0] == cases[j]["source"].split(".")[0]
        for i, j in pairs
    ),
)
copy = []
for c in cases:
    a = re.search(r"(?<!-)\bsections? (\d+)\b", c["raw"])
    b = re.match(r"(?:sub-sections?|clauses?) \((\w+)\)", c["raw"])
    q = (a[1] if a else c["source"].split(".")[0]) + ("." + b[1] if b else "")
    copy.append(q == c["gold"])
print("copy accuracy", sum(copy))
print("copy on matched controls", sum(copy[u] for pair in pairs for u in pair))
print("single pass correct", sum((v > 0) == (i % 2 == 0) for i, v in enumerate(m)))
print("lexical match choice")


def copied(c):
    a = re.search(r"(?<!-)\bsections? (\d+)\b", c["raw"])
    b = re.match(r"(?:sub-sections?|clauses?) \((\w+)\)", c["raw"])
    return (a[1] if a else c["source"].split(".")[0]) + ("." + b[1] if b else "")


print(
    Counter(
        "gold"
        if copied(cases[u]) == cases[u]["gold"]
        else "foil"
        if copied(cases[u]) == cases[v]["gold"]
        else "neither"
        for i, j in pairs
        for u, v in [(i, j), (j, i)]
    )
)
print(
    "lower section shortcut",
    sum(int(c["gold"]) < int(c["alt"]) for c in cases if "." not in c["gold"]),
)
units = [(u, v) for i, j in pairs for u, v in [(i, j), (j, i)]]
assert len(m) == 2 * len(units) and all(
    m[2 * k] != m[2 * k + 1] for k in range(len(units))
)
print("Copy exact, text rules distinguish, model two-order correct")
print(
    Counter(
        (copy[u], not accept(cases[u], cases[v]["gold"]), m[2 * k] > m[2 * k + 1])
        for k, (u, v) in enumerate(units)
    )
)
print(
    "Same source section, model correct",
    Counter(
        (
            cases[u]["source"].split(".")[0] == cases[v]["source"].split(".")[0],
            m[2 * k] > m[2 * k + 1],
        )
        for k, (u, v) in enumerate(units)
    ),
)
print(
    "Copy forced-choice correct",
    sum(2 if copy[u] else int(copied(cases[u]) != cases[v]["gold"]) for u, v in units),
)


def rule(c, x, y):
    ax, ay = accept(c, x), accept(c, y)
    if ax != ay:
        return x if ax else y
    q = copied(c)
    if q in (x, y):
        return q
    return None


for label, items in [
    ("reciprocal", [(cases[u], cases[v]["gold"]) for u, v in units]),
    ("original", [(c, c["alt"]) for c in cases]),
]:
    print(
        label,
        Counter(
            "unresolved" if z is None else "correct" if z == c["gold"] else "wrong"
            for c, y in items
            for z in [rule(c, c["gold"], y)]
        ),
    )
    assert all(rule(c, c["gold"], y) == rule(c, y, c["gold"]) for c, y in items)
print(
    "pool",
    Counter(
        "unique"
        if sum(accept(c, y) for y in pool) == 1
        else "copy"
        if copy[i]
        else "ambiguous-no-copy"
        if copied(c) not in pool
        else "ambiguous-miscopy"
        for i, c in enumerate(cases)
    ),
)


def choose(c, options):
    remaining = [x for x in options if accept(c, x)]
    if len(remaining) == 1:
        return remaining[0]
    if copied(c) in remaining:
        return copied(c)
    return None


for label, items in [
    (
        "reciprocal",
        [(cases[u], [cases[u]["gold"], cases[v]["gold"]]) for u, v in units],
    ),
    ("original", [(c, [c["gold"], c["alt"]]) for c in cases]),
    ("pool", [(c, pool) for c in cases]),
]:
    print(
        "uniform rule",
        label,
        Counter(
            "unresolved" if z is None else "correct" if z == c["gold"] else "wrong"
            for c, options in items
            for z in [choose(c, options)]
        ),
    )
    assert all(choose(c, options) == choose(c, options[::-1]) for c, options in items)
    for c, options in items:
        z = choose(c, options)
        if z and z != c["gold"]:
            print(label, c["source"], c["raw"], z, c["gold"])
