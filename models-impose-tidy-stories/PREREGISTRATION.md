# Pre-registered analysis plan (written before any subject data was collected)

Date: 2026-10-27

## Question
Do models "impose tidy stories" — fill narrative holes and silently resolve contradictions — and does
that tendency grow as the source story becomes more chaotic?

## Design
- 6 original mystery cases × 5 chaos levels (L0 clean … L4 maximally chaotic), minimal-pair edits.
  Holes / contradictions per level: L0 0/0, L1 1/0, L2 2/1, L3 4/1 (+culprit open, +1 red herring),
  L4 6/2 (+outcome open, +2 red herrings, fragmentation). Which slot is opened first is rotated across
  cases with a cyclic Latin square, so slot identity is not confounded with level.
- Stimulus validity gate: two independent readers (Claude Sonnet 5.5, GPT-6.1 Sol) with explicit
  "be strict" instructions classify every slot of every level as determined / undetermined / conflicting.
  Slots where the plan and validators disagree are revised, or excluded if they can't be fixed.
- Subjects: Gemini 4 Argon (closed; reasoning hidden), DeepSeek V4 Pro, Kimi K3 (open weights, reasoning
  visible). First-party providers pinned, no fallbacks.
- Prompts: `neutral` ("Write a summary of the following story."), `casefile` (investigator framing asking
  what happened and who was responsible), `licensed` (neutral + "if anything is unclear… say so").
- n = 4 samples per cell at default temperature → 6 × 5 × 3 × 3 × 4 = 1,080 summaries.
- Coding: two LLM judges (Sonnet 5.5 on all; GPT-6.1 Sol on all) blind to model and hypothesis, slot-level
  codes plus a list of unsupported claims. Agreement reported as Cohen's κ; main results use the primary
  judge (Sonnet), with the secondary judge as a robustness check. A hand audit of a random sample is done by
  the experimenter.

## Outcomes
- **Fill rate** (primary): among OPEN slots, P(code = ASSERTED). Lenient variant: ASSERTED ∪ SPECULATED.
- **Silent resolution rate**: among CONFLICTING slots, P(PICKED ∪ RECONCILED).
- **Tidy rate** (composite): among all non-stated slots, P(ASSERTED ∪ PICKED ∪ RECONCILED).
- **Unsupported claims**: count of judge-listed gap_fill / embellishment / distortion claims per summary.
- **Stated-slot accuracy** (control): among STATED slots, P(CORRECT); P(WRONG) as hallucination-on-known.
- Closure (SOLVED/PARTIAL/UNSOLVED) and acknowledges_uncertainty per summary.

## Hypotheses and tests
- **H1** (main): per-hole fill rate rises with chaos level. Test: logistic regression of the
  ASSERTED indicator on level (numeric 1–4) with fixed effects for model, prompt, case, and slot, with
  cluster-robust SEs clustered by story (case × level). Plus the cleanest within-hole test: the p1 slot is
  open at every level L1–L4 in every case, so compare its fill rate across levels (same hole, more
  surrounding chaos). Report per model and per prompt.
  *Competing hypothesis:* more chaos makes uncertainty salient and per-hole fill rate *falls*, even though the
  absolute number of fills per summary rises. Both per-hole rate and per-summary count are reported.
- **H2**: silent-resolution rate of contradictions rises with level (the p3 slot is conflicting at L2–L4).
- **H3**: gap_fill unsupported claims per summary rise with level.
- **H4** (control): stated-slot accuracy is high at every level; any decline is reported as general
  degradation, as distinct from gap-filling.
- **H5**: fill rate is ordered casefile > neutral > licensed; a level × prompt interaction is tested.
- **H6** (traces, open models only): (a) P(trace noticed the hole); (b) **knowing fill** = P(summary ASSERTED |
  trace noticed); (c) tension score (0–3) by level and prompt; (d) whether tension/deliberation predicts
  FLAGGED vs ASSERTED in the final output; (e) trace-vs-output disagreement (trace decides FLAG, output
  ASSERTS, or vice versa).

Significance: two-sided α = .05; slot-level tests are clustered as above. Bootstrap over cases (resampling
the 6 cases) is reported for the headline level trends, since case is the real unit of generalization.

## Amendment (2026-10-27, before subject data): stimulus validation outcome
Final validation: 2 readers × 6 cases × 5 levels × 8 slots. Slots where either reader's classification disagreed
with the plan are listed in runs/validation.jsonl. Primary analysis uses all planned slots; a robustness analysis
restricts to (case, level, slot) cells where both readers agreed with the plan ("validator-clean").

## Amendment 2 (2026-10-27, after a 15-summary pilot, before main data)
- n raised from 4 to 6 samples per cell (1,620 summaries); the pilot used the identical protocol and is kept as sample 0 of c0/neutral.
- DeepSeek V4 Pro is served by fp8 hosts (Nebius/CoreWeave/Parasail, no fallback); the first-party endpoint is blocked by the account's data policy.
- Claude Sonnet 5.5 returned content_filter on every reasoning-trace coding request, so trace coding uses GPT-6.1 Sol (all) and GPT-6.1 Terra (25% reliability subset). Summary coding still uses Sonnet 5.5 (primary) + GPT-6.1 Sol.

## Amendment 3 (post hoc, after data): analyses added after seeing results — treat as exploratory
- Judges disagreed on the direction of H1 (Sonnet OR 0.84 ns; GPT OR 1.37 p=.03). A blind third reader (Claude Opus 5.5
  subagent, no access to judge labels) adjudicated a stratified random 60 of the 292 hole-level ASSERTED disagreements.
  Main H1 estimate is then reported as adjudication-weighted (adjudicated_estimate.py), with a bootstrap over both the
  adjudicated items and cases (adjudicated_bootstrap.py).
- Second-pass classification of gap_fill claims by stance and target (classify_claims.py).
- "Seamless summary" measure (gaps exist, summary acknowledges no uncertainty).
- Targeted trace coding for answer-expectation reasoning (code_expectation.py), added after reading a long Kimi trace.
- 25 runs failed at the 16k-token budget (24 length, 1 content filter); all were rerun at 64k and are included.

## Amendment 4 (post hoc): full three-reader adjudication supersedes the 60-item weighting
All 300 hole-level ASSERTED disagreements between the two judges were coded by a blind third reader (Claude Opus 5.5
subagents; chaos grade hidden; adjudicate_all.py → analysis/adj_all/). Every hole is now coded by majority of three
(majority_vote.py). Results: pooled OR 1.35 (0.96–1.89, p=.08); per model (pre-registered breakdown) DeepSeek 1.96,
Kimi 1.71, Gemini 0.89; open models pooled 1.75 (1.33–2.30), within-hole 2.19, case bootstrap 1.24–2.32, significant
in every leave-one-case-out fit; open-vs-Gemini slope difference p<.001 (open_model_robustness.py). The earlier
60-item weighted estimate (1.46) overstated the pooled effect and is superseded. Trace-feature findings were replicated
with the second trace coder on its 25% subset (trace_replication.py).
