"""Evaluate the same rule on every resolver address, independently of target labels."""

import contextlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

with contextlib.redirect_stdout(io.StringIO()):
    from balanced import choose, accept, copied, units
from cases import secs, cases

# Enumerate from section records and provision paths alone. Include the
# empty path and all intermediate prefixes, even without a separate provision.
address = set()
for section, row in secs.items():
    address.add(section)
    for path in row["paths"]:
        for k in range(1, len(path) + 1):
            address.add(".".join([section, *path[:k]]))
assert all("." not in k for s in secs.values() for path in s["paths"] for k in path)
parsed = {a for a in address if re.fullmatch(r"[1-9]\d*(?:\.[a-z0-9]+)*", a)}
print("excluded by lower-case parser", sorted(address - parsed))
print(
    "inventory by depth",
    len(address),
    sorted(Counter(a.count(".") for a in address).items()),
)


def score(options):
    predicted = []
    sizes = []
    for r in cases:
        # No gold field is passed to the decision function.
        visible = {k: r[k] for k in ["raw", "source", "literal"]}
        z = choose(visible, options)
        assert z == choose(visible, options[::-1])
        predicted.append(z)
        sizes.append(sum(accept(visible, x) for x in options))
    assert all(c["gold"] in options and accept(c, c["gold"]) for c in cases)
    outcomes = [
        "abstain" if z is None else "correct" if z == c["gold"] else "wrong"
        for c, z in zip(cases, predicted)
    ]
    print(
        "candidates, unique survivors, exact, abstain, wrong",
        len(options),
        sizes.count(1),
        *(outcomes.count(k) for k in ["correct", "abstain", "wrong"]),
    )
    if len(options) > 102:
        assert all(z is None or z == copied(c) for z, c in zip(predicted, cases))
        print("all returned addresses agree with copying")
    return outcomes


full = score(sorted(address))
restricted = score(sorted(parsed))
assert full == restricted
narrow = score(sorted({c["gold"] for c in cases}))
print("answer pool to inventory", sorted(Counter(zip(narrow, full)).items()))
if "--lean" in sys.argv:
    with Path("Inventory.lean").open("w") as dst:
        print(
            "import IndiaCode.Bns.Sections\nnamespace IndiaCode.Bns\nset_option maxRecDepth 10000",
            file=dst,
        )
        for i, addr in enumerate(sorted(address)):
            s, *path = addr.split(".")
            print(
                f"theorem inventory{i} : s{s}.has {json.dumps(path)} = true := by decide",
                file=dst,
            )
        print("end IndiaCode.Bns", file=dst)

paired = {i for i, _ in units}
assert len(paired) == 116
for label, subset in [
    ("matched", paired),
    ("remaining", set(range(len(cases))) - paired),
]:
    print(label, len(subset))
    for name, values in [("answer pool", narrow), ("inventory", full)]:
        print(
            name,
            "exact abstain wrong",
            *[
                sum(values[i] == outcome for i in subset)
                for outcome in ["correct", "abstain", "wrong"]
            ],
        )
