# Benchmark method

## Conditions

Same for every row unless noted:

- context 32K, KV int8, thinking off, MTP on;
- PLE table in RAM: on a RAM-backed folder for the packs, placed in locked RAM by the GGUF engine itself;
- server restarted with `--parallel c` for each concurrency level;
- five warm-up requests (100 tokens, temperature 0) before each speed run, not recorded;
- no request reused a cached prefix.

**Speed.** `vllm bench serve` as the client, ShareGPT (V3), 200 requests, seed 0, `--max-concurrency` 1 / 2 / 4 / 8 / 16. Output lengths follow the ShareGPT conversations (vLLM's default). The client sends no temperature, so the server default for thinking off applies: temperature 0.7, top_p 0.8, top_k 20, presence penalty 1.5. Reported value: total output tokens per second. Every data point completed 200 of 200 requests. Concurrency 32 was not run: the launcher accepts `--parallel` up to 16.

**JamC-QA.** 2,309 test questions, 3-shot (the first 3 dev questions), temperature 0, `max_tokens` 8, one request at a time. The first character 0-3 in the answer is the chosen option. Pairs are compared per question with the McNemar exact test (two-sided).

**Launch.**

| Rows | How the server was started |
|---|---|
| GGUF, 2 GPUs | `strata launch --family qwen4-35b-a3b --model ud-q4_k_xl --model-path <shards> --gpu 0,1 --mtp on --context 32k --effort off --parallel c` with the stock engine package. The engine got `--spec 3 --spec-min-p 0.5`, and `--batch c` for c of 2 or more |
| Compact, 1 GPU | `strata launch --family qwen4-35b-a3b --model compact --model-path <packs> --gpu 0 --ple q8 --mtp on --context 32k --effort off --parallel c` with the stock engine package. The engine got `--spec 2` |
| Balanced and Ultra, 1 and 2 GPUs | The server started directly with a run config, as in [patches/README.md](../patches/README.md#3-run-through-the-strata-server-how-the-benchmarks-ran), with our own builds of the engine: the patched build for 2 GPUs, an unmodified build of the same base commit for 1 GPU. The engine got `--spec 2` |

- **GGUF and concurrency.** For the GGUF build, MTP is used at concurrency 1 only. With batch slots (`--batch`) the launcher does not turn on MTP for the slots. Expert residency on the cards was 100 % at c=1 and 97 / 95 / 90 / 80 % with 2 / 4 / 8 / 16 slots.
- **The pack engine and concurrency.** `strata-q4-lite` serves one request at a time. The server accepts concurrent requests and queues them, so throughput stays flat and the waiting time grows.
- **Packed copies and the elastic tier.** These follow the engine defaults. Compact on 1 GPU builds packed copies and uses the elastic tier. On 2 GPUs the elastic tier is off, and packed copies are built on GPU 0 only for Ultra and on both cards for Balanced. Balanced and Ultra on 1 GPU build no packed copies.

Raw results are in [`results/`](../results/). JamC-QA is published as summaries (accuracy, per-category breakdown, McNemar table), not per-question outputs.

## A benchmark client that drops response bodies

While a request waits for its first token, Strata sends an SSE comment line (`: keep-alive`). `vllm bench serve` from vLLM 0.19.1 (`0.19.1.dev6`, the version in our client image) strips each received chunk before parsing it. That removes the blank line after the comment, so the `data:` lines that follow are never parsed. The run still reports success.

What it looked like in our first GGUF run (discarded):

- throughput did not rise with concurrency (90.6 / 66.0 / 124.6 / 106.7 / 33.0 tok/s at c = 1 / 2 / 4 / 8 / 16);
- the same 200 requests produced 43,985 output tokens at c=1 and 23,354 at c=8;
- median TTFT of 0 ms, and empty generated text for 194 of 200 requests at c=2.

This was fixed upstream in vLLM PR [#51172](https://github.com/vllm-project/vllm/pull/51172) ("Preserve SSE output across transport chunk boundaries", merged 2026-10-14). The fix is in v0.33.0 and later. With an older client, change the chat request function so that it skips only empty chunks instead of stripping every chunk. That is what we did: a two-line change, mounted into the client container.

After any run against a server that sends SSE comments, count the requests with empty generated text and the requests with TTFT 0. All numbers in this repository are from the fixed client, and both counts are 0 for every data point ([`results/README.md`](../results/README.md)).
