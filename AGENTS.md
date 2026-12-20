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

## Reproducible checks

Work from the Git root containing quickstart.py. Use [the source map](applications/forgetproof/IMPLEMENTATION.md) to locate the implementation and its independent oracle. Keep edits focused, reproduce the defect first and add a smallest failing synthetic case. Never regenerate baselines just to match changed behavior.

```bash
python3 quickstart.py --doctor
python3 tools/validate.py --public
python3 -B -m unittest discover -s applications/forgetproof/tests -p 'test_*.py' -v
```

For native proof work on an authorized Linux host follow [BUILD.md](BUILD.md). Run `./tools/fetch-rattle.sh` and `./tools/fetch-rattle.sh --check` before the wrapper commands. Build sequentially. After both modes and workflow, run the [native matrix](BUILD.md#native-regression-matrix). Check [browser behavior](PAGES.md#browser-regression) separately. Frozen journals and local CPU models are optional. Their absence means full-study evidence is incomplete. Keep live generation distinct from rescoring. Report commit, platform, exact commands, failures, skipped prerequisites and artifact hashes.

## Example tasks

* “Trace the revoked purchase from fixtures through the wire contract. Explain what the host must authenticate.”
* “Check this checkout with doctor and quickstart. Report the saved checkpoint and next decisions.”
* “Run python3 tools/validate.py --public and distinguish recomputed results from recorded model counters.”
* “Reproduce the failing test with the smallest synthetic stream. Compare the independent oracle and both native modes. Preserve the original assertion.”
* “Before extending the policy, specify the new observer, a distinguishing suffix, migration behavior and affected proof obligations.”
* “Reproduce the 32-byte coverage result. Compare exact varints and show abstentions at 16 bytes.”
