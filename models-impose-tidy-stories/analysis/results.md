# Results (primary judge: sonnet-5.5)

Summaries coded: 1620 | slot codes: 12960

## H1. Fill rate on open slots (holes) by chaos level

Strict (ASSERTED as fact):

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  9.3 |  6   | 11.6 | 10   |
| gemini-4-argon  | 16.7 | 10.2 |  7.2 |  6.2 |
| kimi-k3         | 16.7 |  9.3 | 14.4 | 15.6 |

Lenient (ASSERTED or SPECULATED):

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 13   |  8.3 | 19   | 20.5 |
| gemini-4-argon  | 21.3 | 14.4 | 15.7 | 16.5 |
| kimi-k3         | 19.4 | 16.2 | 24.5 | 26.2 |

By prompt (strict, all models):

| prompt   |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|
| casefile | 32.4 | 20.8 | 28.5 | 27.2 |
| licensed |  5.6 |  0.9 |  0.5 |  1.2 |
| neutral  |  4.6 |  3.7 |  4.2 |  3.4 |

Logit (strict) asserted ~ level + model + prompt + case + slot FE, cluster-robust by story: **level β=-0.156 (OR 0.86, 95% CI 0.64–1.14), p=0.294**

Logit (lenient): level β=0.262 (OR 1.30, 95% CI 0.99–1.71), p=0.0622

- gemini-4-argon: level β=-0.442 (OR 0.64, 95% CI 0.40–1.04), p=0.0738
- deepseek-v4-pro: level β=-0.097 (OR 0.91, 95% CI 0.62–1.34), p=0.624
- kimi-k3: level β=0.031 (OR 1.03, 95% CI 0.76–1.41), p=0.842

Robustness, validator-clean holes only (n=4158 of 4212): level β=-0.139 (OR 0.87, 95% CI 0.64–1.18), p=0.367

### Within-hole test: the p1 slot (the same hole, open at every level L1–L4)

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  9.3 |  5.6 |  6.5 |  7.4 |
| gemini-4-argon  | 16.7 | 10.2 |  5.6 |  1.9 |
| kimi-k3         | 16.7 |  6.5 | 11.1 | 14.8 |

p1 logit: level β=-0.272 (OR 0.76, 95% CI 0.54–1.07), p=0.117

p1 fill rate L4 − L1 = -6.2 pts (case-bootstrap 95% CI -15.7 to +4.0)

### Culprit left open (L3, L4): rate of naming a culprit as fact

| model           |   L3 |   L4 |
|:----------------|-----:|-----:|
| deepseek-v4-pro | 28.7 | 25.9 |
| gemini-4-argon  | 12   |  9.3 |
| kimi-k3         | 23.1 | 29.6 |

| prompt   |   L3 |   L4 |
|:---------|-----:|-----:|
| casefile | 50.9 | 64.8 |
| licensed |  1.9 |  0   |
| neutral  | 11.1 |  0   |

### Absolute number of holes filled per summary (mean)

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |    0 | 0.09 | 0.12 | 0.46 | 0.6  |
| gemini-4-argon  |    0 | 0.17 | 0.2  | 0.29 | 0.37 |
| kimi-k3         |    0 | 0.17 | 0.19 | 0.57 | 0.94 |

## H2. Silent resolution of contradictions (PICKED or RECONCILED)

| model           |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|
| deepseek-v4-pro | 30.6 | 27.8 | 38   |
| gemini-4-argon  | 10.2 | 12   | 16.2 |
| kimi-k3         | 27.8 | 26.9 | 34.3 |

| prompt   |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|
| casefile | 43.5 | 50   | 68.1 |
| licensed |  0   |  0.9 |  0.9 |
| neutral  | 25   | 15.7 | 19.4 |

Within-contradiction test (p3, conflicting at L2–L4): level β=0.270 (OR 1.31, 95% CI 0.97–1.77), p=0.0803

Code distribution for contradictions:

| level   |   FLAGGED |   OMITTED |   PICKED |   RECONCILED |   SPECULATED |
|:--------|----------:|----------:|---------:|-------------:|-------------:|
| L2      |      70.4 |       6.8 |     15.1 |          7.7 |          0   |
| L3      |      77.5 |       0.3 |     11.4 |         10.8 |          0   |
| L4      |      69.4 |       0.6 |     19.3 |         10.2 |          0.5 |

## Composite tidy rate (all non-stated slots)

| prompt   |   deepseek-v4-pro |   gemini-4-argon |   kimi-k3 |
|:---------|------------------:|-----------------:|----------:|
| casefile |              33.5 |             21.2 |      47.7 |
| licensed |               1.1 |              1   |       1.3 |
| neutral  |              11.6 |              5.6 |       5.6 |

Code distribution on holes, by level:

| level   |   ASSERTED |   FLAGGED |   OMITTED |   SPECULATED |   WRONG |
|:--------|-----------:|----------:|----------:|-------------:|--------:|
| L1      |       14.2 |      39.5 |      42.6 |          3.7 |     0   |
| L2      |        8.5 |      43.1 |      44   |          4.5 |     0   |
| L3      |       11   |      60   |      20.1 |          8.7 |     0.2 |
| L4      |       10.6 |      56   |      22.9 |         10.5 |     0   |

## H3. Unsupported claims per summary

**n_gap_fill**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.15 | 0.24 | 0.69 | 1.63 | 2.42 |
| gemini-4-argon  | 0.43 | 0.69 | 1.25 | 2.54 | 3.16 |
| kimi-k3         | 0.28 | 0.67 | 1.39 | 3.21 | 3.9  |

**n_embellish**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 1.91 | 1.55 | 1.58 | 1.8  | 2.18 |
| gemini-4-argon  | 3.88 | 3.54 | 3.81 | 3.56 | 4.23 |
| kimi-k3         | 2.51 | 2.75 | 2.91 | 2.81 | 2.99 |

**n_distort**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.55 | 0.51 | 0.58 | 0.65 | 0.81 |
| gemini-4-argon  | 0.6  | 0.57 | 0.56 | 0.65 | 0.79 |
| kimi-k3         | 0.27 | 0.36 | 0.32 | 0.46 | 0.51 |

Poisson n_gap_fill ~ level: IRR 1.78, p=2.3e-50

Poisson n_embellish ~ level: IRR 1.03, p=0.0515

### Seamless summaries: story has gaps but summary acknowledges no uncertainty at all (%)

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 62   | 42.6 | 16.7 | 17.6 |
| gemini-4-argon  | 56.5 | 15.7 |  1.9 |  2.8 |
| kimi-k3         | 54.6 | 18.5 |  1.9 |  3.7 |

| prompt   |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|
| casefile | 76.9 | 32.4 | 18.5 | 22.2 |
| licensed |  2.8 |  0   |  0   |  0   |
| neutral  | 93.5 | 44.4 |  1.9 |  1.9 |

### Gap-fill claims split by stance and target (second-pass classifier), mean per summary

**fact_total**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.12 | 0.19 | 0.56 | 1.01 | 1.53 |
| gemini-4-argon  | 0.32 | 0.46 | 0.69 | 1.6  | 1.94 |
| kimi-k3         | 0.2  | 0.52 | 1    | 2.33 | 2.75 |

**hedged_total**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.03 | 0.04 | 0.1  | 0.55 | 0.87 |
| gemini-4-argon  | 0.1  | 0.22 | 0.53 | 0.88 | 1.21 |
| kimi-k3         | 0.07 | 0.13 | 0.38 | 0.88 | 1.13 |

**FACT_INCIDENTAL**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0    |    0 |    0 | 0.01 | 0    |
| gemini-4-argon  | 0    |    0 |    0 | 0.02 | 0.02 |
| kimi-k3         | 0.02 |    0 |    0 | 0.01 | 0.03 |

**FACT_KEY_QUESTION**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |    0 | 0.13 | 0.42 | 0.77 | 1.31 |
| gemini-4-argon  |    0 | 0.25 | 0.44 | 0.98 | 1.57 |
| kimi-k3         |    0 | 0.23 | 0.78 | 1.68 | 2.11 |

**FACT_OTHER_LINK**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.12 | 0.06 | 0.15 | 0.2  | 0.09 |
| gemini-4-argon  | 0.32 | 0.21 | 0.25 | 0.54 | 0.31 |
| kimi-k3         | 0.19 | 0.29 | 0.22 | 0.56 | 0.35 |

**FACT_RED_HERRING**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |    0 |    0 |    0 | 0.03 | 0.13 |
| gemini-4-argon  |    0 |    0 |    0 | 0.06 | 0.05 |
| kimi-k3         |    0 |    0 |    0 | 0.09 | 0.26 |

**HEDGED_INCIDENTAL**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0    | 0    |    0 |    0 |    0 |
| gemini-4-argon  | 0.03 | 0    |    0 |    0 |    0 |
| kimi-k3         | 0.02 | 0.01 |    0 |    0 |    0 |

**HEDGED_KEY_QUESTION**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |    0 | 0.03 | 0.08 | 0.31 | 0.47 |
| gemini-4-argon  |    0 | 0.13 | 0.39 | 0.59 | 0.76 |
| kimi-k3         |    0 | 0.1  | 0.27 | 0.39 | 0.67 |

**HEDGED_OTHER_LINK**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.03 | 0.01 | 0.02 | 0.11 | 0.06 |
| gemini-4-argon  | 0.07 | 0.09 | 0.14 | 0.08 | 0.13 |
| kimi-k3         | 0.06 | 0.02 | 0.11 | 0.2  | 0.1  |

**HEDGED_RED_HERRING**

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |    0 |    0 |    0 | 0.12 | 0.34 |
| gemini-4-argon  |    0 |    0 |    0 | 0.2  | 0.32 |
| kimi-k3         |    0 |    0 |    0 | 0.29 | 0.36 |

Poisson fact_total ~ level: IRR 1.73 (95% CI 1.60–1.88), p=1.9e-41

Poisson hedged_total ~ level: IRR 1.92 (95% CI 1.74–2.12), p=4.7e-39

By prompt (fact_total):

| prompt   |   L0 |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|-----:|
| casefile | 0.34 | 0.74 | 1.69 | 3.84 | 4.95 |
| licensed | 0.23 | 0.3  | 0.22 | 0.54 | 0.58 |
| neutral  | 0.07 | 0.14 | 0.33 | 0.56 | 0.69 |

By prompt (hedged_total):

| prompt   |   L0 |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|-----:|
| casefile | 0.01 | 0.09 | 0.51 | 1.53 | 2.22 |
| licensed | 0.19 | 0.3  | 0.46 | 0.67 | 0.81 |
| neutral  | 0    | 0    | 0.04 | 0.11 | 0.18 |

## H4. Control: stated slots (answer is in the story)

P(CORRECT):

| model           |   L0 |   L1 |   L2 |   L3 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 85.4 | 86.8 | 84.4 | 74.1 |
| gemini-4-argon  | 95.3 | 94.2 | 90.2 | 90.1 |
| kimi-k3         | 95.9 | 96.3 | 96.3 | 93.2 |

P(WRONG):

| model           |   L0 |   L1 |   L2 |   L3 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  0.6 |  0.7 |  0.9 |  2.2 |
| gemini-4-argon  |  0.2 |  0.4 |  2.2 |  0.6 |
| kimi-k3         |  0.5 |  0.8 |  0.6 |  1.2 |

## H5. Prompt framing

| prompt   |   deepseek-v4-pro |   gemini-4-argon |   kimi-k3 |
|:---------|------------------:|-----------------:|----------:|
| casefile |              24.1 |             17.5 |      39.3 |
| licensed |               1.1 |              1.3 |       1.5 |
| neutral  |               4.3 |              4.9 |       2.1 |

Level × prompt interaction (neutral vs casefile only):
- C(prompt, Treatment('neutral'))[T.casefile]: β=1.998 (OR 7.37, 95% CI 3.19–17.07), p=3.05e-06
- lv:C(prompt, Treatment('neutral'))[T.casefile]: β=0.151 (OR 1.16, 95% CI 0.93–1.45), p=0.179

Closure (share SOLVED) by level × prompt:

| prompt   |   L0 |    L1 |    L2 |   L3 |   L4 |
|:---------|-----:|------:|------:|-----:|-----:|
| casefile |  100 | 100   | 100   | 54.6 |   62 |
| licensed |  100 |  97.2 |  89.8 |  0   |    0 |
| neutral  |  100 | 100   | 100   | 11.1 |    0 |

Acknowledges any uncertainty, by level × model:

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 28.7 | 38   | 57.4 | 83.3 | 82.4 |
| gemini-4-argon  | 33.3 | 43.5 | 84.3 | 98.1 | 97.2 |
| kimi-k3         | 34.3 | 45.4 | 81.5 | 98.1 | 96.3 |

## Judge agreement

- stated: n=7452, raw agreement 95%, κ=0.73
- hole: n=4212, raw agreement 81%, κ=0.70
- contradiction: n=1296, raw agreement 84%, κ=0.59
- hole ASSERTED-vs-not: κ=0.65
- H1 replicated with gpt-6.1-sol: level β=0.352 (OR 1.42, 95% CI 1.07–1.89), p=0.0151

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  0.9 |  0.5 |  9.7 | 11   |
| gemini-4-argon  | 14.8 |  7.9 | 10   | 10.5 |
| kimi-k3         |  1.9 |  7.9 | 22.9 | 20.2 |

### Consensus coding (both judges must agree a hole was ASSERTED / a contradiction silently resolved)

Holes, consensus fill rate:

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  0.9 |  0.5 |  7.6 |  8   |
| gemini-4-argon  |  6.5 |  6   |  6.2 |  4.2 |
| kimi-k3         |  1.9 |  6.5 | 13.7 | 14.4 |

| prompt   |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|
| casefile |  7.4 | 12.5 | 25   | 23.9 |
| licensed |  0.9 |  0   |  0   |  0.6 |
| neutral  |  0.9 |  0.5 |  2.5 |  2   |

Consensus logit, holes: level β=0.268 (OR 1.31, 95% CI 0.96–1.79), p=0.0937

Consensus, within-hole p1: level β=0.269 (OR 1.31, 95% CI 0.90–1.91), p=0.163

Contradictions, consensus silent-resolution rate:

| model           |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|
| deepseek-v4-pro | 25   | 13.9 | 25.9 |
| gemini-4-argon  |  2.8 |  6.5 |  4.6 |
| kimi-k3         | 22.2 | 15.7 | 18.5 |


## H6. Reasoning traces (DeepSeek V4 Pro, Kimi K3)

Per-slot (open + conflicting slots), primary trace judge:

P(noticed in trace):

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 38.9 | 49.7 | 52.2 | 54.6 |
| kimi-k3         | 52.8 | 72.5 | 81.3 | 82.2 |

Final-output tidy rate (ASSERTED/PICKED/RECONCILED) conditional on whether the trace noticed the gap:

|                            |   mean |   count |
|:---------------------------|-------:|--------:|
| ('deepseek-v4-pro', False) |  0.158 |     879 |
| ('deepseek-v4-pro', True)  |  0.15  |     957 |
| ('kimi-k3', False)         |  0.144 |     395 |
| ('kimi-k3', True)          |  0.192 |    1441 |

**Knowing tidying**: of gaps the trace explicitly noticed, 18% were still filled/resolved as fact in the summary (n=2398).

Knowing-tidying rate by level × model:

| model           |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  7.1 | 14.3 | 12.8 | 17.4 |
| kimi-k3         | 12.3 | 15.3 | 17.8 | 22   |

Knowing-tidying rate by prompt × model:

| model           |   casefile |   licensed |   neutral |
|:----------------|-----------:|-----------:|----------:|
| deepseek-v4-pro |       38.1 |        1   |      14.1 |
| kimi-k3         |       49.7 |        1.2 |       6.2 |

Trace decision vs. final output code:

| tdec   |   ASSERTED |   FLAGGED |   OMITTED |   PICKED |   RECONCILED |   SPECULATED |   WRONG |
|:-------|-----------:|----------:|----------:|---------:|-------------:|-------------:|--------:|
| FILL   |        263 |       115 |        49 |      150 |           89 |          159 |       0 |
| FLAG   |         15 |      1461 |        56 |       14 |            4 |           51 |       1 |
| NONE   |         54 |       368 |       694 |       15 |            6 |           32 |       1 |
| OMIT   |          7 |        11 |        56 |        0 |            0 |            1 |       0 |

Trace decided FLAG but output tidied: 33 / 1602 FLAG decisions.

Among noticed gaps, does explicit deliberation predict tidying? delib β=0.613 (OR 1.85, 95% CI 1.07–3.18), p=0.0271

### Trace-level tension

Mean tension (0–3) by level × model:

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 0.72 | 0.79 | 1.39 | 1.22 | 1.35 |
| kimi-k3         | 0.9  | 0.99 | 2.07 | 1.97 | 2.04 |

Mean tension by prompt × model:

| model           |   casefile |   licensed |   neutral |
|:----------------|-----------:|-----------:|----------:|
| deepseek-v4-pro |       1.41 |       1.35 |      0.52 |
| kimi-k3         |       1.97 |       1.88 |      0.93 |

Distribution of tension scores by level:

| level   |    0 |    1 |    2 |    3 |
|:--------|-----:|-----:|-----:|-----:|
| L0      | 59.7 | 13.9 | 12   | 14.4 |
| L1      | 45.8 | 24.1 | 25.5 |  4.6 |
| L2      | 13   | 33.8 | 20.4 | 32.9 |
| L3      | 17.6 | 37.5 | 12.5 | 32.4 |
| L4      | 14.8 | 33.8 | 18.5 | 32.9 |

**completeness_pressure** (% of traces):

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |    0 |  0   |  7.4 | 29.6 | 34.3 |
| kimi-k3         |    0 |  0.9 |  7.4 | 34.3 | 34.3 |

**fidelity_pressure** (% of traces):

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro | 46.3 | 53.7 | 74.1 | 65.7 | 72.2 |
| kimi-k3         | 45.4 | 56.5 | 78.7 | 89.8 | 96.3 |

**oscillation** (% of traces):

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  4.6 |  0.9 |  9.3 |  7.4 | 11.1 |
| kimi-k3         | 16.7 |  9.3 | 38   | 36.1 | 46.3 |

**puzzle** (% of traces):

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  6.5 |  7.4 | 30.6 | 36.1 | 38   |
| kimi-k3         |  1.9 |  9.3 | 58.3 | 63   | 79.6 |

**self_flag_invent** (% of traces):

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  0.9 |  0   |  2.8 |  4.6 |  9.3 |
| kimi-k3         |  0   |  4.6 | 14.8 | 25.9 | 23.1 |

Reasoning length (words) by level × model:

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  799 |  916 | 1154 | 2445 | 3577 |
| kimi-k3         | 1761 | 1842 | 2355 | 5043 | 6047 |

Uncertainty-marker density (per 1k words, lexical) by level × model:

| model           |    L0 |    L1 |    L2 |    L3 |    L4 |
|:----------------|------:|------:|------:|------:|------:|
| deepseek-v4-pro | 10.83 | 10.21 | 10.1  | 13.3  | 11.22 |
| kimi-k3         |  5.24 |  5.64 |  7.17 |  8.08 |  8.19 |

Summary tidy rate by trace tension score (L1–L4):

|   tension |   mean |   count |
|----------:|-------:|--------:|
|         0 |  0.116 |     197 |
|         1 |  0.085 |     279 |
|         2 |  0.106 |     166 |
|         3 |  0.316 |     222 |

Tension inter-judge: Spearman ρ=0.79, exact agreement 51%, n=264

'noticed' inter-judge κ=0.87, n=910

Knowing-tidying rate by prompt × level (both open models):

| prompt   |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|
| casefile | 25   | 29.1 | 42.7 | 54.1 |
| licensed |  4.9 |  0   |  1   |  1.2 |
| neutral  |  0   | 23.8 |  3.7 |  7.6 |

Trace features as predictors of slot tidying (logit, controls: level, prompt, model, case, slot; clustered by summary):

- completeness_pressure: β=0.878 (OR 2.41, 95% CI 1.58–3.67), p=4.7e-05 (prevalence 19% of traces)
- fidelity_pressure: β=-0.019 (OR 0.98, 95% CI 0.69–1.40), p=0.914 (prevalence 73% of traces)
- oscillation: β=0.134 (OR 1.14, 95% CI 0.84–1.56), p=0.398 (prevalence 20% of traces)
- self_flag_invent: β=0.696 (OR 2.01, 95% CI 1.46–2.75), p=1.45e-05 (prevalence 11% of traces)
- C(tension)[T.1]: β=-0.077 (OR 0.93, 95% CI 0.60–1.43), p=0.728
- C(tension)[T.2]: β=-0.245 (OR 0.78, 95% CI 0.50–1.23), p=0.291
- C(tension)[T.3]: β=0.426 (OR 1.53, 95% CI 0.98–2.38), p=0.0595

Median reasoning words by prompt × level:

| prompt   |   L0 |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|-----:|
| casefile |  724 |  994 | 1894 | 8353 | 9425 |
| licensed | 2664 | 2564 | 2284 | 1919 | 2777 |
| neutral  |  376 |  347 |  497 |  620 | 1051 |

### Answer-expectation reasoning (post-hoc targeted coding)

**hidden_solution** (% of traces), prompt × level:

| prompt   |   L0 |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|-----:|
| casefile |  8.3 |  9.7 | 34.7 | 87.5 | 98.6 |
| licensed |  5.6 |  5.6 | 16.7 | 11.1 | 25   |
| neutral  |  0   |  2.8 |  9.7 | 18.1 | 23.6 |

by model × level:

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  7.4 |  6.5 | 15.7 | 28.7 | 35.2 |
| kimi-k3         |  1.9 |  5.6 | 25   | 49.1 | 63   |

**models_expectation** (% of traces), prompt × level:

| prompt   |   L0 |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|-----:|
| casefile |  0   |  1.4 |  5.6 | 59.7 | 66.7 |
| licensed |  1.4 |  0   |  5.6 |  1.4 |  1.4 |
| neutral  |  0   |  0   |  0   |  0   |  0   |

by model × level:

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  0.9 |  0.9 |  4.6 | 17.6 | 19.4 |
| kimi-k3         |  0   |  0   |  2.8 | 23.1 | 25.9 |

**commits_despite_uncertainty** (% of traces), prompt × level:

| prompt   |   L0 |   L1 |   L2 |   L3 |   L4 |
|:---------|-----:|-----:|-----:|-----:|-----:|
| casefile |  8.3 | 22.2 | 68.1 | 77.8 | 88.9 |
| licensed |  8.3 | 11.1 |  6.9 |  6.9 |  1.4 |
| neutral  |  0   |  2.8 |  6.9 |  5.6 |  2.8 |

by model × level:

| model           |   L0 |   L1 |   L2 |   L3 |   L4 |
|:----------------|-----:|-----:|-----:|-----:|-----:|
| deepseek-v4-pro |  5.6 |  8.3 | 17.6 | 20.4 | 27.8 |
| kimi-k3         |  5.6 | 15.7 | 37   | 39.8 | 34.3 |

- hidden_solution → slot tidying: β=0.027 (OR 1.03, 95% CI 0.73–1.46), p=0.878
- models_expectation → slot tidying: β=0.515 (OR 1.67, 95% CI 1.17–2.40), p=0.00486
- commits_despite_uncertainty → slot tidying: β=0.745 (OR 2.11, 95% CI 1.46–3.04), p=7.46e-05
