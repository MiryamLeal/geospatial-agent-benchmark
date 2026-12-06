# Contributing

Thank you for helping improve the benchmark. Issues and pull requests are welcome in English or Spanish.

## Ground rules
- **Standard library only** for `benchmark/`, `tools/` and `tests/`. No new dependencies.
- **Never include** personal data, session/thread ids, transcript text, local absolute paths, tokens or credentials. `make audit` must report 0 findings (`make audit-strict` before a release) and `make test` must pass.
- **Do not change** `spec/SPEC.md`, `data/fixtures/` or `results/original/` (the published instrument and record). Corrections to the historical record are made by *adding* a dated note
  (see `results/original/CORRECTIONS.md` for the style), not by rewriting it. Scoring changes require a new criterion version and a CHANGELOG entry; old scores stay reproducible.
- Keep the evaluation honest: separate **observations** from **interpretations**, report repetitions and deviations.

## Workflow
1. Open an issue describing the change (bug, methodological concern, new task, new results).
2. Fork, branch, implement with tests. Run `make all` and `make audit`. If tables change, run `make report` and commit the regenerated files.
3. Open a pull request; CI re-runs data regeneration, tests, published-results verification, report freshness and the privacy audit.

## Submitting new results
Place a directory under `results/community/<run-id>/` with `meta.json` (from `results/meta.template.json`), `result.json` and `logs/` produced by `harness.py evaluate`, plus the solution in `results/community/<run-id>/solution/`.
State the dataset (official seed or a private seed — then publish the seed after the study), the number of repetitions, model identifiers exactly as reported by the tool, and every protocol deviation.
Results from a modified spec or dataset are a different condition and must be labelled so.

## Reporting methodological problems
Concerns about scoring validity, spec ambiguity (like L1), contamination or bias are as valuable as code fixes. Please open an issue titled `[methodology] ...`.

By contributing you agree that code is licensed MIT and data/results/docs CC BY 4.0.
