# What does a successful reference check establish?

The existing resolver checks whether a proposed address exists. To test whether that could also grade a translation, keep the alternatives fixed and change the source. Each of 58 pairs provides two sources and two orders. Both options exist, so existence alone accepts all 232 choices.

Run from this directory with Python 3. The scripts use the repository's parsed Act and original resolver.

    python3 balanced.py
    python3 capcheck.py

The first command reconstructs the pairs and scores saved A/B logits from Qwen2.5-0.5B-Instruct. The model preferred A in 231 passes, scoring 117/232. Comparing margins across orders yielded 112/116 correct items. A text check followed by copying to break ties solved all 116. Applied to all 102 candidate addresses on each of 156 references, the same rule got 138 right, abstained 17 times and omitted one explanation label. These rules were developed on this corpus. This is a test of agreement with the encoding, with no independent legal assessment.

The second command compares 468 greedy generations at caps of 14 and 32 tokens. Every prefix matched, with unchanged parsed and exact counts across the three prompt variants. Each cap record stores the index, prefix agreement, content length, short output and extended output.

To repeat inference in a disposable checkout, cache Qwen/Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775. The CPU run used PyTorch 2.16.0 and Transformers 5.18.0. These commands overwrite saved logits and extended outputs.

    export HF_HUB_OFFLINE=1
    python3 balanced.py --run
    python3 cap.py
    python3 capcheck.py

OpenAI Codex prepared this analysis with review and methodological input from Anthropic Claude Opus 5.6.
