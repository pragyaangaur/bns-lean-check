from pathlib import Path
import json, torch, transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

torch.set_num_threads(4)
model = "Qwen/Qwen2.5-0.5B-Instruct"
print(model, torch.__version__, transformers.__version__)
tok = AutoTokenizer.from_pretrained(
    model, revision="7ae557604adf67be50417f59c2c2f167def9a775", padding_side="left"
)
m = AutoModelForCausalLM.from_pretrained(
    model, revision="7ae557604adf67be50417f59c2c2f167def9a775", dtype=torch.float32
).eval()
rows = []
for s in json.load(open(Path(__file__).resolve().parents[2] / "data/bns.json"))[
    "sections"
]:
    for r in s["refs"]:
        if r["kind"] != "internal":
            continue
        for context in (False, True):
            prompt = """Return the FIRST target of the marked legislative reference as a dot-separated path starting with section number. Include parent labels. For a local reference use the enclosing section unless context specifies another. Examples: section 25 -> 25, sub-section (3) of section 40 -> 40.3, clause (b) in 42.1 -> 42.1.b. Output only the path."""
            prompt += "\nSource: " + ".".join(r["from"])
            if context:
                prompt += "\nText: " + s["provisions"][r["prov"]]["text"]
            prompt += "\nMarked reference: " + r["raw"] + "\nPath:"
            rows.append(
                tok.apply_chat_template(
                    [dict(role="user", content=prompt)],
                    tokenize=False,
                    add_generation_prompt=True,
                )
            )
original = list(rows)
from cases import cases

for i in range(0, len(cases), 8):
    rows = []
    for c in cases[i : i + 8]:
        prompt = f"""Source address: {c["source"]}
Citation: {c["raw"]}
What is the first cited section number? Include only explicitly cited subparts after a dot. Use the source section if no section is given. Reply only with the number and any subparts. Do not write the word section."""
        rows.append(
            tok.apply_chat_template(
                [dict(role="user", content=prompt)],
                tokenize=False,
                add_generation_prompt=True,
            )
        )
    original += rows


old = list(map(json.loads, open("outputs.jsonl"))) + list(
    map(json.loads, open("simple.jsonl"))
)
assert len(original) == len(old) == 468
eos = m.generation_config.eos_token_id
eos = {eos} if isinstance(eos, int) else set(eos)
with open("cap.jsonl", "w") as f:
    for i in range(0, len(original), 8):
        x = tok(original[i : i + 8], padding=True, return_tensors="pt")
        with torch.inference_mode():
            y = m.generate(**x, max_new_tokens=32, do_sample=False)
        for j, ids in enumerate(y[:, x.input_ids.shape[1] :].tolist()):
            idx = i + j
            a = tok.decode(ids[:14], skip_special_tokens=True)
            b = tok.decode(ids, skip_special_tokens=True)
            length = next((k for k, t in enumerate(ids) if t in eos), len(ids))
            print(json.dumps([idx, a == old[idx], length, a, b]), file=f, flush=True)
print("done")
