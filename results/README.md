# Results

Measured on 2026-12-05, Strata 0.2.27, 2 x RTX 4060 Ti 16 GB. One run per data point. Conditions: [docs/benchmark-method.md](../docs/benchmark-method.md).

| Path | Contents |
|---|---|
| `speed/<configuration>/c<N>.json` | `vllm bench serve --save-detailed` output at concurrency N: per-request input/output lengths, TTFT, inter-token latencies, generated texts, and the aggregate metrics |
| `jamc-qa/summary.md`, `jamc-qa/summary.json` | JamC-QA accuracy, per-category breakdown, chosen-option counts and the pairwise McNemar table. Per-question outputs are not published |

The generated texts in the speed results are the model's replies to the ShareGPT prompts. A few prompts are in Korean or Chinese, and so are their replies.

## Configurations

| Directory | Configuration | Engine |
|---|---|---|
| `speed/gguf-2gpu/` | GGUF UD-Q4_K_XL, 2 GPUs | `strata` (GGUF engine), stock package 0.1.74, via `strata launch` |
| `speed/compact-1gpu/` | Compact pack, 1 GPU | `strata-q4-lite`, stock package 0.1.74, via `strata launch` |
| `speed/balanced-2gpu-split/` | Balanced pack, 2 GPUs (layer split) | `strata-q4-lite` built from `nabe2030/Strata:q4lite-2gpu` (844e22ab) |
| `speed/ultra-2gpu-split/` | Ultra pack, 2 GPUs (layer split) | same build as above |
| `speed/balanced-1gpu/` | Balanced pack, 1 GPU | `strata-q4-lite` built from unmodified Strata (f73230db), same build steps |
| `speed/ultra-1gpu/` | Ultra pack, 1 GPU | same build as above |

## Speed summary (generated from the JSON files)

ShareGPT, 200 requests, seed 0. Output tok/s is total output tokens divided by the run time. "Empty" counts requests with no generated text and "TTFT 0" requests with a time to first token of 0; both are checks for the client issue described in the benchmark method.

### GGUF UD-Q4_K_XL, 2 GPUs

| c | Completed | Output tok/s | Total tok/s | Median / p99 TTFT, ms | Median / p99 TPOT, ms | Output tokens | Duration, s | Empty | TTFT 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200/200 | 90.14 | 182.23 | 255.9 / 511.6 | 10.15 / 14.28 | 44,102 | 489.3 | 0 | 0 |
| 2 | 200/200 | 104.22 | 209.51 | 249.6 / 507.9 | 16.93 / 25.73 | 44,597 | 427.9 | 0 | 0 |
| 4 | 200/200 | 154.23 | 312.04 | 263.3 / 628.2 | 23.52 / 48.78 | 44,034 | 285.5 | 0 | 0 |
| 8 | 200/200 | 200.07 | 402.99 | 301.8 / 1801.5 | 36.36 / 58.72 | 44,422 | 222.0 | 0 | 0 |
| 16 | 200/200 | 184.82 | 370.85 | 408.5 / 5294.4 | 78.28 / 202.83 | 44,765 | 242.2 | 0 | 0 |

### Compact pack, 1 GPU

| c | Completed | Output tok/s | Total tok/s | Median / p99 TTFT, ms | Median / p99 TPOT, ms | Output tokens | Duration, s | Empty | TTFT 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200/200 | 82.56 | 164.92 | 192.1 / 1083.2 | 11.09 / 18.76 | 45,165 | 547.0 | 0 | 0 |
| 2 | 200/200 | 82.25 | 165.66 | 2462.0 / 9341.7 | 11.13 / 19.90 | 44,423 | 540.1 | 0 | 0 |
| 4 | 200/200 | 82.28 | 164.71 | 7090.4 / 27000.8 | 11.06 / 18.71 | 44,975 | 546.6 | 0 | 0 |
| 8 | 200/200 | 82.65 | 165.55 | 16921.2 / 58892.7 | 10.96 / 18.77 | 44,915 | 543.5 | 0 | 0 |
| 16 | 200/200 | 82.43 | 165.05 | 29565.3 / 170281.8 | 11.03 / 18.78 | 44,955 | 545.4 | 0 | 0 |

### Balanced pack, 2 GPUs (layer split)

| c | Completed | Output tok/s | Total tok/s | Median / p99 TTFT, ms | Median / p99 TPOT, ms | Output tokens | Duration, s | Empty | TTFT 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200/200 | 76.76 | 154.49 | 203.0 / 1171.5 | 11.81 / 20.77 | 44,488 | 579.6 | 0 | 0 |
| 2 | 200/200 | 77.39 | 155.09 | 2620.8 / 9652.5 | 11.83 / 20.67 | 44,874 | 579.9 | 0 | 0 |
| 4 | 200/200 | 76.65 | 154.65 | 7718.7 / 26396.6 | 11.87 / 19.58 | 44,271 | 577.6 | 0 | 0 |
| 8 | 200/200 | 77.25 | 155.58 | 18735.7 / 50178.6 | 11.81 / 19.60 | 44,432 | 575.2 | 0 | 0 |
| 16 | 200/200 | 77.21 | 155.47 | 30224.1 / 140292.4 | 11.79 / 17.64 | 44,454 | 575.7 | 0 | 0 |

### Ultra pack, 2 GPUs (layer split)

| c | Completed | Output tok/s | Total tok/s | Median / p99 TTFT, ms | Median / p99 TPOT, ms | Output tokens | Duration, s | Empty | TTFT 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200/200 | 64.05 | 128.67 | 212.2 / 1241.2 | 14.50 / 25.00 | 44,651 | 697.2 | 0 | 0 |
| 2 | 200/200 | 63.73 | 128.95 | 2987.5 / 11850.3 | 14.45 / 24.71 | 44,019 | 690.8 | 0 | 0 |
| 4 | 200/200 | 64.03 | 128.85 | 9162.2 / 29710.5 | 14.55 / 24.72 | 44,507 | 695.1 | 0 | 0 |
| 8 | 200/200 | 64.17 | 128.91 | 19740.5 / 60431.9 | 14.36 / 24.79 | 44,655 | 695.9 | 0 | 0 |
| 16 | 200/200 | 63.77 | 127.95 | 37995.6 / 219713.1 | 14.60 / 24.68 | 44,764 | 702.0 | 0 | 0 |

### Balanced pack, 1 GPU

| c | Completed | Output tok/s | Total tok/s | Median / p99 TTFT, ms | Median / p99 TPOT, ms | Output tokens | Duration, s | Empty | TTFT 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200/200 | 32.00 | 64.40 | 421.4 / 2977.8 | 25.15 / 41.32 | 44,481 | 1390.2 | 0 | 0 |

### Ultra pack, 1 GPU

| c | Completed | Output tok/s | Total tok/s | Median / p99 TTFT, ms | Median / p99 TPOT, ms | Output tokens | Duration, s | Empty | TTFT 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200/200 | 19.91 | 40.05 | 663.3 / 4724.8 | 39.33 / 66.14 | 44,540 | 2237.0 | 0 | 0 |

## GPU utilization at concurrency 1

Mean of `nvidia-smi` samples taken every 5 s during the c=1 run.

| Configuration | GPU 0 | GPU 1 |
|---|---:|---:|
| GGUF UD-Q4_K_XL, 2 GPUs | 34.4 % | 61.7 % |
| Compact pack, 1 GPU | 94.0 % | 0.0 % |
| Balanced pack, 2 GPUs (layer split) | 40.1 % | 54.5 % |
| Ultra pack, 2 GPUs (layer split) | 32.6 % | 60.7 % |
| Balanced pack, 1 GPU | 97.8 % | 0.0 % |
| Ultra pack, 1 GPU | 98.8 % | 0.0 % |
