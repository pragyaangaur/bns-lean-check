# What does a successful reference check establish?

The existing resolver checks whether a proposed address exists. To test whether that could also grade a translation, keep the alternatives fixed and change the source. Each of 58 pairs provides two sources and two orders. Both options exist, so existence alone accepts all 232 choices.

Run from this directory with Python 3. The scripts use the repository's parsed Act and original resolver.

    python3 balanced.py
    python3 capcheck.py

The first command reconstructs the pairs and scores saved A/B logits from Qwen2.5-0.5B-Instruct. The model preferred A in 231 passes, scoring 117/232. Comparing margins across orders yielded 112/116 correct items. A text check followed by copying to break ties solved all 116. When each item was given all 102 distinct gold addresses from the evaluation set, the same rule got 138 of 156 right, abstained 17 times and omitted one explanation label. The correct address is always in this list by construction. These rules were developed on this corpus. This is a test of agreement with the encoding, with no independent legal assessment.

The second command compares 468 greedy generations at caps of 14 and 32 tokens. Every prefix matched, with unchanged parsed and exact counts across the three prompt variants. Each cap record stores the index, prefix agreement, content length, short output and extended output.

To repeat inference in a disposable checkout, cache Qwen/Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775. The CPU run used PyTorch 2.16.0 and Transformers 5.18.0. These commands overwrite saved logits and extended outputs.

    export HF_HUB_OFFLINE=1
    python3 balanced.py --run
    python3 cap.py
    python3 capcheck.py

## What if the candidates come from the entire corpus?

Run `python3 inventory.py` to construct a pool from every section and all prefixes of its provision paths, without using the reference answers. This gives 1,418 distinct addresses. Seven in section 335 have uppercase labels outside the free-response parser. The results below hold both with and without them.

| Candidates per reference | Exact | Abstained | Wrong |
|---|---:|---:|---:|
| 102 answers observed in the evaluation set | 138 | 17 | 1 |
| 1,411 parseable addresses | 124 | 21 | 11 |
| 1,418 addresses | 124 | 21 | 11 |

The text check leaves a single address on 82 of the 156 references under the full inventory. Every address the rule returns agrees with simple copying. Holding the 116 reciprocal items fixed gives 116 correct with the two original paired options and 110 with the full inventory. The full inventory solves 14 of the other 40 items. The apparent improvement over copying depends on which candidates are available.

To check the full list in Lean, run the following from this directory. The first command writes or replaces Inventory.lean and the rest use the existing project. Each generated theorem checks one positive resolution. Completeness of the enumeration follows from the Python construction and is outside those proofs.

    python3 inventory.py --lean
    cd ../../lean
    lake build IndiaCode.Bns.Sections
    lake env lean ../analyses/reference-grading/Inventory.lean

## Which fields affect the choice?

Run `python3 ablate.py` with NumPy to rescore the stored logits. The script deletes combinations of the source address, provision text and marked phrase from the same prompts. It preserves the answer options and compares both orders. Of 116 references, the model got 58 right with options alone, 39 with source alone, 78 with text alone and 83 with the marked phrase alone. It got 112 with all fields. Removing the provision left the score at 112 but reversed six choices, three in each direction. Because fields can repeat information, this comparison cannot establish what the model used internally.

Run `python3 robustness.py` to check generation caps and missing labels. Excluding the 21 cases with an absent external section number and all seven deeper targets leaves 128. The span and context prompts still produce 35 and nine wrong but existing addresses, respectively. This exclusion does not guarantee that every remaining answer is visible in the source.

To regenerate the seven additional sets of logits with the same cached checkpoint, run `python3 ablate.py --generate` in the offline environment described above. It overwrites `ablation.jsonl`.

OpenAI Codex prepared this analysis with review and methodological input from Anthropic Claude Opus 5.6.

## Literal single targets

Run `python3 literal.py` here. Two exact forms name a section alone or a numbered subsection of a named section. Both numbers can be read directly. All 79 extracted addresses agree with the sole recorded target. At 14 tokens, disagreements among resolved predictions are 28/31 for spans, 5/7 with context and 13/13 for simplified inputs. These denominators exclude unresolved outputs. Repeated destinations matter too. The 156 references have 102 distinct first targets and the 119 singletons have 81.

## What survives the choice of span?

Run `python3 boundaries.py` with NumPy and the saved outputs. Sixteen of 79 explicit forms begin immediately after a list ending in “) of ”. Omitting them leaves 20 disagreements among 23 resolved span responses on 63 items. In a separate test, dropping the marked words makes 18 reciprocal pairs identical except for the intended answer. An order-invariant deterministic choice can therefore solve at most 98 of 116. The margin rule gets 18/36 on those pairs and 75/80 elsewhere.
