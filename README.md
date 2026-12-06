# Qwen4-35B-A3B on 2 x RTX 4060 Ti 16 GB with Strata

Layer split for Strata's pack engine (`strata-q4-lite`), with benchmarks on two 16 GB GeForce cards.

[Strata](https://github.com/Niko1221/Strata) 0.2.27 runs the official Qwen4-35B-A3B `.strata` packs on **one GPU only**, even with `--gpu 0,1`. This repository contains:

- the cause, traced in the 0.2.27 source;
- what uses both cards today (the Unsloth GGUF build);
- a **layer split for `strata-q4-lite`** written for this work (patch + branch), verified against the single-GPU engine;
- speed and Japanese-QA benchmarks for every configuration;
- a test of upstream PR [#8097](https://github.com/Niko1221/Strata/pull/8097) (same feature, wider scope) on 2 x 16 GB.

Measured on 2026-12-05 with Strata 0.2.27. One run per data point.
Japanese article: [Qiita](https://qiita.com/nabe2030/items/a62cd9f34dfd9b356f4b).

![Speed at concurrency 1 and JamC-QA accuracy](figs/fig1_summary.png)

## Upstream debugging: MTP on two GPUs

On two RTX 4060 Ti 16 GB cards, the Qwen4 UD-Q4_K_XL GGUF build loaded the MTP draft layer with `STRATA_MTP_KEEP` unset and accepted 129 of 178 draft tokens. The reporter of Strata #7893 credited this run and savic-labs’ three-GPU test with helping rule out layer splitting itself as the cause of a missing draft layer. On the reporter’s two RTX 3090s, updating Strata Terminal from 0.2.26 to 0.2.28 restored MTP with the same configuration and engine (0.1.74). The specific change responsible was not isolated. [Our two-GPU log](https://github.com/Niko1221/Strata/issues/7893#issuecomment-7434121786) · [Reporter’s follow-up and measurements](https://github.com/Niko1221/Strata/issues/7893#issuecomment-7439227027)

## Results

| Configuration | GPUs | Engine | tok/s, 1 user | tok/s, 8 concurrent | JamC-QA |
|---|---|---|---:|---:|---:|
| Unsloth GGUF UD-Q4_K_XL | 2 | `strata` (GGUF), stock | **90.14** | **200.07** | 53.66 % |
| Compact pack | 1 | `strata-q4-lite`, stock | 82.56 | 82.65 | 49.98 % |
| Balanced pack | 2 | `strata-q4-lite` + layer split | 76.76 | 77.25 | 53.92 % |
| Ultra pack | 2 | `strata-q4-lite` + layer split | 64.05 | 64.17 | **54.79 %** |
| Balanced pack | 1 | `strata-q4-lite`, unmodified | 32.00 | – | – |
| Ultra pack | 1 | `strata-q4-lite`, unmodified | 19.91 | – | – |

- **Packs use one GPU in 0.2.27.** The pack engine has no multi-GPU code path. The server prints a "layer split across GPUs" log line anyway.
- **The GGUF build is the best choice on this hardware today.** It already splits across both cards, and it is the only configuration whose throughput grows with concurrent requests.
- **The layer split makes the large packs 3.2x (Ultra) and 2.4x (Balanced) faster** than on one card, because all experts now fit in VRAM. They are still slower than the GGUF build.
- **The quality gap comes from the Compact quantization, not the engine.** Compact is 3.7 to 4.8 points lower on JamC-QA than each of the other three (McNemar p < 0.001). Balanced, Ultra and GGUF do not differ significantly.

"Stock" means the official engine package. "Unmodified" means our build of the same upstream source without the patch. See [Limitations](#limitations).

## Quick start

### Use both GPUs today (no patch)

```
strata launch --family qwen4-35b-a3b --model ud-q4_k_xl \
  --model-path <folder with the UD-Q4_K_XL shards> --gpu 0,1 --mtp on
```

On this machine the GGUF engine put layers 0-18 on GPU 0, and layers 19-39 and the head on GPU 1. 100 % of the experts were in VRAM at a 32K context (99 % at 128K), and MTP was active. The full launch line we benchmarked is in [docs/benchmark-method.md](docs/benchmark-method.md#conditions).

### Run the packs on both GPUs (patched engine)

1. Apply [`patches/`](patches/) to Strata 0.2.27 (commit `f73230db`), or check out [`nabe2030/Strata:q4lite-2gpu`](https://github.com/nabe2030/Strata/tree/q4lite-2gpu).
2. Build `strata-q4-lite` as described in [`patches/README.md`](patches/README.md#2-build-the-engine).
3. Start the Strata server from the patched `terminal/` folder with a run config that lists two GPUs (`"gpu": [0, 1]`, `"layer_split": "auto"`). The server then passes `--layer-split auto` to the pack engine. The run config and commands we used are in [`patches/README.md`](patches/README.md#3-run-through-the-strata-server-how-the-benchmarks-ran).

We ran the patched engine inside the official image, by starting the server directly; we did not run it through `strata launch`. Pod settings: [`k8s/strata-pod-patched-engine.yaml`](k8s/strata-pod-patched-engine.yaml).

If you are following upstream, use PR [#8097](https://github.com/Niko1221/Strata/pull/8097) instead: it covers more (see [below](#upstream-pr-8097-on-2-x-16-gb)).

## Test machine

| Item | Value |
|---|---|
| GPUs | 2 x GeForce RTX 4060 Ti 16 GB, PCIe 4.0 x8 each, attached to the CPU |
| CPU / RAM | Ryzen 5 5600 / 128 GB |
| OS / driver | Linux (kernel 6.8), NVIDIA driver 615.71.09 |
| Strata | 0.2.27, image `ghcr.io/niko1221/strata:0.2.27-cuda13`, engine package 0.1.74 |
| Model | Packs: [`strata-engine/Qwen4-35B-A3B-Strata`](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata). GGUF: [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) (UD-Q4_K_XL) |
| Runtime | Kubernetes v1.35 GPU pod (NVIDIA GPU Operator, `nvidia.com/gpu: 2`) |

At IoT Media Laboratory we are evaluating Kubernetes GPU pods for running local LLM servers, so everything here ran in a pod with the official Strata image. Pod settings: [docs/kubernetes-gpu-pod.md](docs/kubernetes-gpu-pod.md).

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) is a mixture-of-experts model: 35B parameters, 3B of them active per token (8 routed experts and 1 shared expert out of 256 per layer, 40 layers). On top of that it has a 20B-parameter n-gram embedding table, which Strata calls the "PLE table", and a 2B-parameter MTP layer, which Strata uses as the draft for speculative decoding.

| Pack | File size | Avg. bits per expert weight | Experts in VRAM on one 16 GB card |
|---|---:|---:|---:|
| Compact | 11.49 GB | 2.13 | 100 % |
| Balanced | 22.64 GB | 4.85 | 58 % |
| Ultra | 28.08 GB | 6.21 | 43 % |

File sizes and bits are from the pack's model card. The last column is from the single-GPU benchmark runs (32K context, MTP on).

## Why the packs use one GPU

`strata launch --family qwen4-35b-a3b --model ultra --gpu 0,1` prints

```
[strata] layer split across GPUs [0, 1] (auto)
```

while `nvidia-smi` shows about 16 GB on GPU 0 and a few MiB on GPU 1. Balanced and Compact also stay on GPU 0. Users report the same in [#7880](https://github.com/Niko1221/Strata/issues/7880) and [#8000](https://github.com/Niko1221/Strata/issues/8000). [#8011](https://github.com/Niko1221/Strata/issues/8011) is the GGUF-side counterpart: there the engine can split, but setup writes a single GPU.

In the 0.2.27 source:

- Packs run on `strata-q4-lite`, which takes a single integer `--device` / `--gpu` and calls `cudaSetDevice` once. It has no layer-split or second-device code.
- The server filters engine flags through `STRATA_SERVE_FLAGS`; `--layer-split` is not in that list.
- The log line is printed from the run config alone, without checking which engine is used.

The packs simply have no multi-GPU support yet, and the log line suggests otherwise.

## Layer split for strata-q4-lite

Layer splitting itself is not new: Strata's GGUF engine has it. This work brings the same design to the pack engine. No code was taken from the GGUF engine; see [how it was written](docs/layer-split.md#how-it-was-written).

- Each GPU holds a contiguous range of layers and their experts, hottest first.
- The only data crossing the cut is the residual stream (32 KB per token), through pinned host memory. No P2P is needed.
- The last GPU runs the final mixer, `lm_head` and MTP. MTP verification is split across the cards so speculative decoding keeps working.
- `--layer-split auto|K`. `auto` balances VRAM and keeps all PLE layers on one card. It cut at layer 21 here for both packs.
- The single-GPU path is unchanged. The elastic tier is off when split.

Verified against an unmodified single-GPU build of the same commit:

| Check | Ultra, 2 GPUs | Balanced, 2 GPUs |
|---|---|---|
| Experts in VRAM | 10240 / 10240 (1 GPU: 43.9 %) | 10240 / 10240 (1 GPU: 59.0 %) |
| Greedy token ids, 5 prompts x 64 tokens (packed copies off) | 5/5 identical | 5/5 identical |
| MTP on vs off, greedy | 5/5 identical | 5/5 identical |
| 19 checks through the server | all passed | all passed |

The first three rows ran the engine directly at an 8K context; at the benchmark's 32K context one card holds 43.1 % and 58.0 %.

Design details, the verification list, and the memory layout for long prompts: [docs/layer-split.md](docs/layer-split.md).

Code: [`patches/`](patches/) (against 0.2.27) and [`nabe2030/Strata:q4lite-2gpu`](https://github.com/nabe2030/Strata/tree/q4lite-2gpu).

## Benchmarks

Context 32K, KV int8, thinking off, MTP on, PLE table in RAM. The server was restarted with `--parallel c` for each concurrency level. Method and raw data: [docs/benchmark-method.md](docs/benchmark-method.md), [`results/`](results/).

### Speed

![Concurrency sweep](figs/fig2_concurrency.png)

Total output tokens per second (ShareGPT, 200 requests). Concurrency 1-4 is personal use; 8-16 is a small team sharing one server.

| Configuration | c=1 | c=2 | c=4 | c=8 | c=16 | Median TTFT, c=1 | Median TTFT, c=8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GGUF UD-Q4_K_XL, 2 GPUs | 90.14 | 104.22 | 154.23 | 200.07 | 184.82 | 0.26 s | 0.30 s |
| Compact, 1 GPU | 82.56 | 82.25 | 82.28 | 82.65 | 82.43 | 0.19 s | 16.9 s |
| Balanced, 2 GPUs (layer split) | 76.76 | 77.39 | 76.65 | 77.25 | 77.21 | 0.20 s | 18.7 s |
| Ultra, 2 GPUs (layer split) | 64.05 | 63.73 | 64.03 | 64.17 | 63.77 | 0.21 s | 19.7 s |

| Pack | 1 GPU (unmodified) | 2 GPUs (layer split) | Gain |
|---|---:|---:|---:|
| Ultra | 19.91 tok/s | 64.05 tok/s | 3.2x |
| Balanced | 32.00 tok/s | 76.76 tok/s | 2.4x |

- The 1-GPU and 2-GPU rows of each pack differ only in the number of GPUs (same server, same steps, builds from the same source), so they show the effect of the split most directly.
- The pack engine serves one request at a time: throughput is flat and waiting time grows with concurrency. The GGUF engine batches requests.
- With a split the two cards take turns. Average GPU utilization at c=1 was 33 % / 61 % (Ultra) and 40 % / 55 % (Balanced), against 98-99 % on one card.
- Ultra is slower than Balanced even though both are fully in VRAM. It reads more expert data per token: its experts take 23.3 GiB, against 18.2 GiB for Balanced.

### JamC-QA (Japanese knowledge)

2,309 questions, 3-shot, temperature 0. Per-category results: [`results/jamc-qa/summary.md`](results/jamc-qa/summary.md).

| Configuration | Correct | Accuracy |
|---|---:|---:|
| Ultra, 2 GPUs (layer split) | 1265 / 2309 | 54.79 % |
| Balanced, 2 GPUs (layer split) | 1245 / 2309 | 53.92 % |
| GGUF UD-Q4_K_XL, 2 GPUs | 1239 / 2309 | 53.66 % |
| Compact, 1 GPU | 1154 / 2309 | 49.98 % |

| Pair (McNemar exact, two-sided) | Difference | p |
|---|---:|---:|
| Ultra vs Compact | +4.81 points | 3.1e-6 |
| Balanced vs Compact | +3.94 points | 1.1e-4 |
| GGUF vs Compact | +3.68 points | 3.9e-4 |
| Ultra vs Balanced | +0.87 points | 0.20 |
| Ultra vs GGUF | +1.13 points | 0.083 |
| Balanced vs GGUF | +0.26 points | 0.74 |

Compact, Balanced and Ultra share the engine, the PLE table and the MTP setting. Only the pack differs, and only Compact drops.

## Upstream PR #8097 on 2 x 16 GB

We were about to open a pull request when another contributor opened one for the same layer split, written independently ([#8088](https://github.com/Niko1221/Strata/pull/8088), replaced by [#8097](https://github.com/Niko1221/Strata/pull/8097)). It does more: it fills each card's elastic tier, speeds up prefill, and adds a conversation cache. Two pull requests for one feature only add work for the maintainer, so we did not open ours. We reported our results there and tested #8097 (commit `38f6fefc`) on this machine:

- Ultra and Balanced: all experts on the two cards.
- MTP on vs off: 5/5 identical in every configuration.
- The same 19 server checks: all passed.
- Long prompts are faster than with our branch: 27 s vs 43 s for 31K tokens and 41 s vs 86 s for 63K tokens (Ultra; informal timings, not a benchmark).

For long prompts #8097 is the better implementation. Our branch stays available as a small reference: 487 lines added, defaults unchanged. It also includes the server-side wiring that lets a run config with `"gpu": [0, 1]` reach the split.

## Limitations

- One run per data point; a difference of a few percent may not hold across runs.
- ShareGPT prompts are short. Long-prompt and large-context behaviour (how a coding harness uses the server) was not benchmarked.
- The remaining gap to the GGUF build is not attributed. Expert size, the cards taking turns, the packed copies and the build all differ between rows.
- The GGUF and Compact rows used `strata launch` with the stock engine package. The layer-split rows and the 1-GPU Balanced/Ultra rows used our own engine builds (CUDA 13.0, built for the RTX 4060 Ti only) and a server started directly with a run config.
- The branch is based on 0.2.27 and is not rebased onto later releases.

## Repository layout

```
README.md
docs/
  layer-split.md          design, verification, memory layout for long prompts
  kubernetes-gpu-pod.md   pod settings, and what changes without containers
  benchmark-method.md     conditions, and a benchmark-client pitfall with SSE comments
figs/                     figures (generated by make_figs.py)
patches/                  layer split against Strata 0.2.27, with build and run steps
results/                  raw speed results, JamC-QA summaries and McNemar table
k8s/                      example pod manifests (stock image, patched engine)
make_figs.py
LICENSE
```

## Links

- [#7880 comment](https://github.com/Niko1221/Strata/issues/7880#issuecomment-7435368077): cause, and the GGUF route for two GPUs
- [#8097 comment 1](https://github.com/Niko1221/Strata/pull/8097#issuecomment-7435367753): our results and the server-side wiring
- [#8097 comment 2](https://github.com/Niko1221/Strata/pull/8097#issuecomment-7439942337): #8097 tested on 2 x 16 GB
- [#7893 comment](https://github.com/Niko1221/Strata/issues/7893#issuecomment-7434121786): MTP stays on with a 2-GPU split of the GGUF build
- [#8090](https://github.com/Niko1221/Strata/issues/8090): our report: tokenizer not fetched when `--model-path` is given
- Server-side wiring: commit [`98e823f9`](https://github.com/nabe2030/Strata/commit/98e823f967e9ebff7a8838b6791e1de67c1a7758)

## License

MIT. The patch modifies Strata, which is MIT-licensed (Copyright (c) 2026 Niko1221 and the Strata contributors). See [`LICENSE`](LICENSE).
