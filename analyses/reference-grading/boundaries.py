"""Sensitivity to fragmented spans and identical inputs after field deletion."""

import contextlib
import io
import json
from pathlib import Path

with contextlib.redirect_stdout(io.StringIO()):
    from literal import cases, exists, parse, pure, rows
    from ablate import select, stimuli, choices
import numpy as np

# A section number following a closing parenthesis can be a fragment of a list.
fragments = {
    i
    for i in pure
    if cases[i]["raw"].startswith("section ")
    and cases[i]["text"].partition(cases[i]["raw"])[0].endswith(") of ")
}
assert len(fragments) == 16
assert all(cases[i]["text"].count(cases[i]["raw"]) == 1 for i in fragments)
remaining = pure - fragments
pred = {i: parse(rows[2 * i][3]) for i in remaining}
resolved = {i: y for i, y in pred.items() if exists(y)}
wrong = sum(y != cases[i]["gold"] for i, y in resolved.items())
print(len(remaining), "retained", len(resolved), "resolved", wrong, "different")
assert (len(remaining), len(resolved), wrong) == (63, 23, 20)

# A and B trade places across the second item of each reciprocal pair.
prompts = [select(s, "st") for s in stimuli]
identical = np.array(
    [
        prompts[i] == prompts[i + 3] and prompts[i + 1] == prompts[i + 2]
        for i in range(0, len(prompts), 4)
    ]
)
logits = [json.loads(s) for s in Path("ablation.jsonl").read_text().splitlines()]
z = np.array([r[2:] for r in logits if r[0] == "st"])
correct = choices(z).reshape(-1, 2)
assert identical.sum() == 18 and np.all(correct[identical].sum(1) == 1)
print(
    "identical pairs",
    identical.sum(),
    "order-invariant ceiling",
    correct.size - identical.sum(),
)
print(
    "distinguishable correct", correct[~identical].sum(), "of", correct[~identical].size
)
assert correct[~identical].sum() == 75
