# Original record (historical, Spanish)

These files are the operator's records of the original runs, preserved as written, with **only** these edits: identifiers of local agent sessions/threads/jobs, local paths and temporary-directory
paths were removed (replaced by `[redacted-id]`, `[redacted-job]`, `[redacted-path]`, …), and JSON files carry an `_anonymization` note. Index files no longer have session columns.

- `COMPARISON_ABC.md` … `COMPARISON_ABCDEFG.md` — successive comparison reports (earlier ones were never rewritten; later ones supersede them; the last is the most complete).
- `CORRECTIONS.md` — corrections of earlier statements (the correction prevails; the original text stays). `INCIDENTS.md` — protocol incident I1. `LIMITATIONS.md` — L1–L3. `METHODOLOGY.md` — criterion v1 → v2.
- `runs/` — per-run `meta.json`, `result.json`, logs. `v1/` — superseded criterion and harness. `baseline.json`, `index.csv`.

Statements such as "I verified…" refer to the operator (the author). The tools named there (`usage-recorder`, the Codex plugin) are the author's local measurement setup; `usage-recorder` is not part of this release.
For a consolidated, current account see [`docs/results.md`](../../docs/results.md).
