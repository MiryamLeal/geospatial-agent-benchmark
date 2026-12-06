# Running new experiments

1. **(Recommended) Use a private dataset** so the public truth cannot contaminate the run:
   ```sh
   python3 benchmark/generate_dataset.py --seed 424242 --out-dir workspace/data-424242 --truth workspace/truth-424242.json
   export GAB_FIXTURES=$PWD/workspace/data-424242 GAB_TRUTH=$PWD/workspace/truth-424242.json
   ```
   Keep the seed and truth private until the study is complete. The official dataset (seed `20261205`) remains the common reference for comparisons with the published runs.
2. **Prepare an isolated working directory** containing exactly what the agent may see (`input/` and `INSTRUCTIONS.md`):
   ```sh
   python3 benchmark/prepare_scenarios.py workspace/H
   ```
   Give the agent only that directory, the same Python 3.14.3, no network and no access to this repository. Record every deviation.
3. **Let the agent work**; note start/end timestamps and any human interventions. Do not edit the agent's code.
4. **Describe the run** by copying `results/meta.template.json` to `workspace/H.meta.json` and filling it in. Do not include session ids, local paths or transcript text.
5. **Time the baseline once per machine, then evaluate:**
   ```sh
   python3 benchmark/harness.py baseline
   python3 benchmark/harness.py evaluate --scenario-path workspace/H --run-id H-mymodel-low-01 --meta workspace/H.meta.json
   ```
   Output: `results/local/H-mymodel-low-01/{result.json,logs/,out/}` and a row in `results/local/index.csv`.
6. **Report honestly:** number of repetitions (use ≥ 3 per configuration if you want to say anything about variance), model identifiers as recorded, protocol deviations, and
   the L1-alt score next to the official one (`python3 benchmark/sensitivity.py` for archived runs; adapt `alt_blocks` for your `out/`).
7. **Share results** by pull request under `results/community/` following [`CONTRIBUTING.md`](../CONTRIBUTING.md).

Changing the instructions (`--spec`, a translation, extra hints) or the dataset creates a **new condition**; do not pool it with the published runs.
