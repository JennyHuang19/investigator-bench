# Tidy stories under chaos

Do models fill narrative holes with invented answers, and does that grow as a story gets more chaotic?
Six original mysteries × five chaos grades (L0 clean → L4 chaotic), summarized by Gemini 4 Argon, DeepSeek V4 Pro
and Kimi K3 under three prompt framings, 6 samples per cell (1,620 summaries). Reasoning traces of the two open
models are coded for gap awareness and completeness-vs-fidelity tension.

- `PREREGISTRATION.md` — hypotheses, outcomes, tests, and every later amendment (post-hoc analyses are flagged).
- `stimuli/` — `SPEC.md` (design) and `c0.json`–`c5.json` (all five levels per case, with per-level answer keys).
- `runs/` — raw JSONL: `validation`, `summaries` (incl. reasoning), `judgments`, `trace_codes`, `claim_labels`,
  `expectation_codes`; `truncated_16k.jsonl` holds the 13 originals that were regenerated at 64k.
- `analysis/results.md` — full pre-registered results tables; `analysis/report.html` — the write-up.

Pipeline (set `OR_KEY_FILE` or `OPENROUTER_API_KEY`; env: `~/envs/tidy`):
`validate_stimuli.py` → `run_subjects.py --n 6` → `judge.py` → `code_traces.py` → `classify_claims.py` →
`code_expectation.py` → `analyze.py` → `adjudicate_sample.py 60 11` (+ blind adjudication into
`analysis/adjudication_opus.json`) → `adjudicate_all.py` (+ blind third-reader codes into `analysis/adj_all/codes_*.json`) →
`majority_vote.py` → `open_model_robustness.py` → `trace_replication.py` → `build_report.py`.
(`adjudicated_estimate.py`/`adjudicated_bootstrap.py` are the superseded 60-item weighting, kept for the record.)
All API scripts are resumable: they skip keys already present in their output file.
