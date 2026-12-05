# JamC-QA summaries

Summaries only; per-question outputs are not published. Machine-readable copy: [`summary.json`](summary.json).

- Dataset: sbintuitions/JamC-QA v1.0, test split (2,309 questions)
- 3-shot (the first 3 questions of the dev split), temperature 0, max_tokens 8, thinking off, one request at a time
- Scoring: the first character 0-3 in the answer is the chosen option; no such character counts as a parse failure (wrong)

## Accuracy

| Configuration | Correct | Accuracy | Parse failures | Cut at max_tokens | Chosen option 0 / 1 / 2 / 3 |
|---|---:|---:|---:|---:|---|
| Ultra, 2 GPUs (layer split) | 1265 / 2309 | 54.79 % | 0 | 0 | 881 / 517 / 437 / 474 |
| Balanced, 2 GPUs (layer split) | 1245 / 2309 | 53.92 % | 2 | 2 | 922 / 494 / 418 / 473 |
| GGUF UD-Q4_K_XL, 2 GPUs | 1239 / 2309 | 53.66 % | 0 | 1 | 907 / 516 / 424 / 462 |
| Compact, 1 GPU | 1154 / 2309 | 49.98 % | 0 | 1 | 782 / 522 / 528 / 477 |

Gold option counts: 578 / 574 / 579 / 578. Every configuration picks option 0 more often than the gold distribution.

## By category (accuracy, %)

| Category | n | Ultra, 2 GPUs (layer split) | Balanced, 2 GPUs (layer split) | GGUF UD-Q4_K_XL, 2 GPUs | Compact, 1 GPU |
|---|---:|---:|---:|---:|---:|
| culture | 640 | 56.56 | 56.72 | 54.06 | 52.66 |
| custom | 200 | 61.00 | 57.50 | 60.00 | 57.00 |
| regional_identity | 397 | 45.59 | 45.09 | 45.34 | 43.58 |
| geography | 272 | 45.59 | 44.49 | 45.59 | 37.87 |
| history | 343 | 59.77 | 59.77 | 58.89 | 53.06 |
| government | 110 | 62.73 | 59.09 | 60.91 | 60.91 |
| law | 299 | 57.86 | 57.19 | 57.53 | 50.50 |
| healthcare | 48 | 60.42 | 54.17 | 58.33 | 56.25 |

## Pairwise (McNemar exact test, two-sided)

| A vs B | Both correct | Both wrong | Only A | Only B | Difference (points) | Same choice | p |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ultra, 2 GPUs (layer split) vs Compact, 1 GPU | 930 | 820 | 335 | 224 | +4.81 | 65.14 % | 3.1e-06 |
| Balanced, 2 GPUs (layer split) vs Compact, 1 GPU | 929 | 839 | 316 | 225 | +3.94 | 64.14 % | 0.00011 |
| GGUF UD-Q4_K_XL, 2 GPUs vs Compact, 1 GPU | 915 | 831 | 324 | 239 | +3.68 | 63.75 % | 0.00039 |
| Ultra, 2 GPUs (layer split) vs Balanced, 2 GPUs (layer split) | 1147 | 946 | 118 | 98 | +0.87 | 86.14 % | 0.2 |
| Ultra, 2 GPUs (layer split) vs GGUF UD-Q4_K_XL, 2 GPUs | 1148 | 953 | 117 | 91 | +1.13 | 86.23 % | 0.083 |
| Balanced, 2 GPUs (layer split) vs GGUF UD-Q4_K_XL, 2 GPUs | 1125 | 950 | 120 | 114 | +0.26 | 84.76 % | 0.74 |
