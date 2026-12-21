# Independent work on ForgetProof

The owner maintains this project. Use your own clone or fork for experiments. The repository does not accept issues or external pull requests.

Read the [code of conduct](CODE_OF_CONDUCT.md) and [security guidance](SECURITY.md). Start from a clean branch off main. Reproduce the issue on fictional inputs and retain a failing example. Work from the checkout root. Run `python3 tools/validate.py --public` before and after the change.

* Application changes need a regression test and a clear description of checkpoint compatibility, errors and restart behavior. Keep the oracle independent.
* For native or contract changes use [both builds](BUILD.md#native-build), inspect [proof scope](applications/forgetproof/PROOF_MAP.md), rebuild the workflow, check assumptions and rerun semantic controls. Describe any change to the observer or trusted base explicitly.
* Research changes need seeds, denominators, baselines, invalid outputs and storage accounting. Keep historical data intact. Publish aggregate statistics only after review. Separate new inference from fixed-input rescoring.
* For site changes run the [browser checks](PAGES.md) and inspect mobile and desktop captures.

Record the revision, operating system, Python version, execution mode and commands. Include the smallest synthetic example, expected and observed results, and any checks you could not run. Repeat discrepancies in a clean checkout.

Review the staged diff for local paths and generated files. Do not include model files, private logs, checkpoints from real systems or build outputs.
