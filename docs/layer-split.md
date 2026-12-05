# Layer split for strata-q4-lite

Details for the summary in the [README](../README.md#layer-split-for-strata-q4-lite). Based on Strata 0.2.27.

## Design

- **Contiguous layers per GPU.** Each card holds a contiguous range of layers and the experts of those layers. The experts are placed hottest first into that card's own VRAM. With two cards the VRAM available for experts doubles, which is the point of the change.
- **Hand-off through pinned host memory.** Only the residual streams cross the cut: 4 streams x 2,048 floats, 32 KB per token. The earlier card copies them to a pinned host buffer and the next card copies them in, ordered by CUDA events. No P2P is used.
- **Head and MTP on the last GPU.** The last card runs the final mixer, `lm_head` and the MTP drafter. MTP verify windows are split too. The earlier card runs its part of the verify graph, and the last card verifies and accepts. The earlier card then commits with the accepted count. Without this, speculative decoding would fall back to plain decoding on a split.
- **`--layer-split auto|K`.** `auto` picks the cut from the cards' free memory and the layers' sizes, and keeps all PLE layers on one card. On 2 x 16 GB it chose layer 21 for both Ultra and Balanced: layers 0-20 on GPU 0, layers 21-39, the head and MTP on GPU 1.
- **Server wiring.** The server passes `--layer-split` to the pack engine when the run config lists more than one GPU. Without this, a run config with two GPUs never reaches the split.
- **Per-device RoPE tables.** The RoPE tables of the attention mixers were process-wide, so initializing the second card freed the first card's tables. They are now kept per device.
- **Not included.** The elastic tier is off on a split, and `--vram-budget` is per card. The single-GPU path is unchanged.

### How it was written

The split was written for `strata-q4-lite` in this work. It follows the same design as the layer split of Strata's GGUF engine (`strata`), which we read before starting: residual hand-off through pinned host memory with no P2P, and MTP on the last card. No code was taken from it. The two engines are structured differently, and the hand-off mechanism differs too: the GGUF engine uses mapped host buffers, and this patch uses `cudaMemcpyAsync` with events. The commits that make up the split were written before upstream PR [#8088](https://github.com/Niko1221/Strata/pull/8088) (later [#8097](https://github.com/Niko1221/Strata/pull/8097)) was opened. The one later commit, `0005` (packed copies after MTP), is our own fix for a failure we found in testing.

## Verification

Compared against an unmodified single-GPU build of the same commit.

| Check | Ultra, 2 GPUs | Balanced, 2 GPUs |
|---|---|---|
| Experts in VRAM | 10240 / 10240 (1 GPU, same settings: 4491 = 43.9 %) | 10240 / 10240 (1 GPU, same settings: 6038 = 59.0 %) |
| Greedy token ids, 5 prompts x 64 tokens, packed copies off | identical on 5/5 | identical on 5/5 |
| MTP on vs off (greedy) | identical on 5/5 | identical on 5/5 |
| MTP rounds and acceptance, packed copies off | same as 1 GPU (step 1 / step 2: 0.748 / 0.644) | same as 1 GPU (0.667 / 0.570) |
| 19 checks through the server | all passed | all passed |

The first four rows ran the engine directly with an 8K context and int8 KV (commands in [patches/README.md](../patches/README.md#4-run-the-engine-directly-how-the-output-comparison-ran)). With the benchmark settings (32K context, through the server) one card holds 43.1 % (Ultra) and 58.0 % (Balanced) of the experts.

The 19 server checks ran with a 128K context, int8 KV, MTP on:

- multi-turn recall, and no leak into a new conversation;
- short questions, in Japanese and arithmetic;
- a 3,000-token answer;
- 31K-token and 63K-token prompts with a hidden passphrase;
- thinking on and off;
- client disconnects during prefill, during decoding and during thinking, each followed by a correct answer;
- 60 sequential requests and 2 x 8 concurrent requests.

Engine memory (RSS 1.5-1.7 GiB) and VRAM stayed flat over the run. For the 12 checks with deterministic answers, the answers of Ultra on 2 GPUs matched the single-GPU build word for word on 12/12. So did Balanced with the packed copies off. With the packed copies on, Balanced matched on 10/12 (see below).

## Packed expert copies

When every expert fits in VRAM, the stock engine builds packed S8 copies of the experts and switches to a different kernel path. On 16 GB cards this happens only once a split puts all experts in VRAM. On that path greedy output can diverge from the single-GPU run after a few dozen tokens (at token 43 and 50 in two of the five prompts for Ultra), and MTP acceptance changes.

This is the stock engine's packed path, not something the split adds. `STRATA_Q4_NO_PACK=1` turns the copies off, and the outputs then match the single-GPU run exactly. The benchmarks ran with the default: packed copies on GPU 0 only for Ultra, and on both cards for Balanced.

## Memory layout for long prompts

The last GPU holds its experts, the packed copies, the MTP drafter and the workspace used while reading a long prompt. In our first version the packed copies were built before the MTP drafter, and the drafter then used the memory reserved for the workspace. A 31,644-token prompt (Ultra, 128K context) then failed to allocate the workspace, with 1.8 MiB free on GPU 1, and the engine hung on exit.

The split therefore loads the MTP drafter first. It builds the packed copies afterwards, and only if the reserve (`--vram-reserve`, 1000 MB with MTP) still fits. With this order the 31K-token and 63K-token prompts pass. Upstream [#8075](https://github.com/Niko1221/Strata/pull/8075) deals with a related case on a single large card: the packed copies use more VRAM than is accounted for, and Ultra with MTP fails at start.

## Relation to upstream PR #8097

[#8097](https://github.com/Niko1221/Strata/pull/8097) implements the same split independently. It adds more:

- per-card filling of the elastic tier;
- a prefill stager and larger prompt chunks;
- warm-up before READY;
- a conversation cache.

It selects the split with the `STRATA_Q4_SPLIT` environment variable. The part our branch has and #8097 did not at the time of testing (commit `38f6fefc`) is the server-side wiring for a run config with two GPUs.
