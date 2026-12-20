# Working on ForgetProof

Start with [README.md](README.md), [BUILD.md](BUILD.md) and `git status --short --branch`. Respect the operator's authorized machine and resource limits. Work on synthetic inputs only. Keep unrelated changes intact.

## First pass

1. From the repository root run `python3 quickstart.py` (Windows `py -3.12 quickstart.py`). No downloads are needed.
2. Confirm the saved state `F1 5 500000 300000 0`, then DENY, DENY, ALLOW, DENY. A mismatch or nonzero exit is a failure.
3. Read [the protocol](applications/forgetproof/PROTOCOL.md), [proof map](applications/forgetproof/PROOF_MAP.md) and [counterexamples](applications/forgetproof/research/REVIEW.md) before changing semantics. Check the [pin](tools/fetch-rattle.sh) before installing dependencies.

## Choose checks for the edit

- Python logic or data. Run the walkthrough and targeted unit tests. Keep independent replay separate from the implementation under test.
- Browser explainer. Check `docs/index.html` offline at desktop and mobile widths with a keyboard. Exercise revocation, restart, regrant, overspend, reset and both comparison cases. Keep the simulation label visible.
- Native code or proofs. Read the matching [Rattle](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/rattle/SKILL.md) and [AnTT](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills/antt/SKILL.md) guidance. Use [the native build](BUILD.md#native-build), both modes, negative controls and the binary-to-verdict check. Never replace a failed proof with a weaker contract or claim that the Python demo verifies machine code.
- Model experiments. Confirm authorization, host, resources and local weights first. Preserve malformed answers and prior journals. Record fixed inputs separately from regenerated results.

Keep credentials, model weights, real data, machine names, logs, generated binaries and archives outside Git. Leave the pinned toolchain unchanged. Report the exact revision, checks run and missing evidence. Avoid production, erasure and compliance claims. Do not publish, change visibility or send data externally without explicit authorization.
