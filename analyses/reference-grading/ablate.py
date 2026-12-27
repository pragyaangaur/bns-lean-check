"""Retrospectively remove each source of evidence from the same reciprocal prompts.

Run in the reference grading directory after balanced.py. Regeneration uses
python3 ablate.py --generate with the same offline checkpoint and overwrites
ablation.jsonl. No input contains a reference answer designation.
"""

import contextlib
import io
import json
import sys
from pathlib import Path
import numpy as np

if "--run" in sys.argv:
    raise SystemExit("Use --generate for ablations.")
with contextlib.redirect_stdout(io.StringIO()):
    from balanced import stimuli


def select(original, mask):
    # Exact substring boundaries retain all line breaks in each kept field.
    head, s = original.split("\nSource: ", 1)
    source, s = s.split("\nText: ", 1)
    text, s = s.split("\nMarked reference: ", 1)
    span, options = s.split("\nA: ", 1)
    if "s" in mask:
        head += "\nSource: " + source
    if "t" in mask:
        head += "\nText: " + text
    if "m" in mask:
        head += "\nMarked reference: " + span
    return head + "\nA: " + options


assert all(select(p, "stm") == p for p in stimuli)
masks = ["", "s", "t", "m", "st", "sm", "tm"]
for i in range(0, len(stimuli), 4):
    for j in (0, 1):
        assert select(stimuli[i + j], "") == select(stimuli[i + 3 - j], "")
file = Path("ablation.jsonl")
if "--generate" in sys.argv:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(3)
    kw = dict(
        revision="7ae557604adf67be50417f59c2c2f167def9a775", local_files_only=True
    )
    checkpoint = "Qwen/Qwen2.5-0.5B-Instruct"
    tok = AutoTokenizer.from_pretrained(checkpoint, padding_side="left", **kw)
    model = AutoModelForCausalLM.from_pretrained(
        checkpoint, dtype=torch.float32, **kw
    ).eval()
    ids = [tok.encode(l, add_special_tokens=False)[0] for l in "AB"]
    with file.open("w") as dst, torch.inference_mode():
        for mask in masks:
            prompts = [
                tok.apply_chat_template(
                    [dict(role="user", content=select(p, mask))],
                    tokenize=False,
                    add_generation_prompt=True,
                )
                for p in stimuli
            ]
            for i in range(0, len(prompts), 4):
                x = tok(prompts[i : i + 4], padding=True, return_tensors="pt")
                y = model(**x, logits_to_keep=1, use_cache=False).logits[:, 0, ids]
                for k, row in enumerate(y.tolist()):
                    print(json.dumps([mask, i + k, *row]), file=dst, flush=True)
            print("finished", repr(mask), flush=True)
rec = [json.loads(l) for l in file.read_text().splitlines()]
assert [(r[0], r[1]) for r in rec] == [(m, i) for m in masks for i in range(232)]
print("s = source address, t = provision text, m = marked phrase")
for mask in masks + ["stm"]:
    logits = (
        np.array([r[2:] for r in rec if r[0] == mask])
        if mask != "stm"
        else np.array(
            [json.loads(l) for l in Path("balanced.jsonl").read_text().splitlines()]
        )
    )
    assert logits.shape == (232, 2)
    margin = logits[:, 0] - logits[:, 1]
    delta = margin[::2] - margin[1::2]
    print(
        mask or "empty",
        "A choices",
        sum(margin > 0),
        "correct",
        sum(delta > 0),
        "ties",
        sum(delta == 0),
        "both correct",
        sum((delta > 0).reshape(-1, 2).all(1)),
        "min abs",
        min(abs(delta)),
    )
    if not mask:
        assert np.max(abs(delta[::2] + delta[1::2])) < 1e-4


def choices(z):
    differences = z[:, 0] - z[:, 1]
    return differences[::2] > differences[1::2]


full = choices(
    np.array(
        [json.loads(line) for line in Path("balanced.jsonl").read_text().splitlines()]
    )
)
for key in masks:
    reduced = choices(np.array([r[2:] for r in rec if r[0] == key]))
    print(
        key or "empty",
        "full only, reduced only",
        int(sum(full & ~reduced)),
        int(sum(reduced & ~full)),
    )
