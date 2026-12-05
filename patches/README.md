# Patches: layer split for strata-q4-lite (Strata 0.2.27)

Five commits, as `git format-patch` output. They are the commits of the branch [`nabe2030/Strata:q4lite-2gpu`](https://github.com/nabe2030/Strata/tree/q4lite-2gpu) (head `844e22ab`), on top of upstream commit `f73230db` ("Merge v0.2.27 into main").

| Patch | What it changes |
|---|---|
| `0001` | Engine: `--layer-split auto\|K` and `--devices`. One engine per card, chained; hand-off through pinned host memory; MTP windows split across the cards; per-device RoPE tables |
| `0002` | Server: passes `--layer-split <value>` to `strata-q4-lite` when the run config lists more than one GPU |
| `0003` | Engine: fixes from a code review |
| `0004` | Engine: `reset()` waits for the queued window commit before the mixers reset |
| `0005` | Engine: on a split, the packed S8 copies are built after the MTP drafter, and only if they still fit |

13 files, 487 lines added, 95 removed. The single-GPU path is unchanged.

Everything below is what we ran on 2026-12-05. Paths such as `/eng`, `/packs`, `/ram` and `/work` are mount points inside our pod. Replace them with your own.

## 1. Apply

```
git clone https://github.com/Niko1221/Strata.git
cd Strata
git checkout f73230db
git am /path/to/patches/*.patch
```

Or check out the branch directly:

```
git clone -b q4lite-2gpu https://github.com/nabe2030/Strata.git
```

The patches also apply cleanly to the tag `v0.2.27`. We built and tested only the `f73230db` base.

## 2. Build the engine

We built only the `strata-q4-lite` binary, in a container without a GPU:

```dockerfile
# Dockerfile
FROM nvidia/cuda:13.0.2-devel-ubuntu24.04
RUN apt-get update && apt-get install -y --no-install-recommends cmake ninja-build git python3 && rm -rf /var/lib/apt/lists/*
```

```
docker build -t strata-buildenv:cuda13.0.2 .
docker run --rm -u $(id -u):$(id -g) -v "$PWD":/src -w /src strata-buildenv:cuda13.0.2 bash -c "
  cmake -G Ninja -S engine/src/q4lite -B build -DCMAKE_BUILD_TYPE=Release -DQ4LITE_CUDA_ARCH=89 -DQ4LITE_VENDORED_ZSTD=ON &&
  cmake --build build --target strata-q4-lite -j4"
```

- Toolchain: CUDA 13.0.88, GCC 13.3, CMake 3.28.
- `-DQ4LITE_CUDA_ARCH=89` targets the RTX 4060 Ti (Ada) only. Use your card's architecture, or a list (the official package uses `75;86;89;120`).
- The result is `build/strata-q4-lite`. `strata-q4-lite --version` prints `strata-q4-lite 0.1.74.2`.
- For the single-GPU comparison rows we built unmodified `f73230db` the same way.

## 3. Run through the Strata server (how the benchmarks ran)

We used the official image `ghcr.io/niko1221/strata:0.2.27-cuda13` and changed two things:

- **The engine.** The built binary is mounted at `/eng/strata-q4-lite`. The run config points `exe` to that absolute path. The binary looks for the CUDA runtime under `/usr/local/cuda-13.0`, which the image does not have, so `lib_dirs` points to the official engine folder, which contains `libcudart`.
- **The server code.** Patch `0002` changes `terminal/`. The image's own `/opt/strata/terminal` does not pass `--layer-split`. We mounted the patched `terminal/` folder from the branch at `/work/terminal` and started the server from there, with the image's Python.

We did not use `strata launch` for these runs. The launcher writes its own run config, which uses the packaged engine and the image's server code.

Run config, Ultra on two GPUs (`cfg-ultra-2gpu.json`):

```json
{
 "exe": "/eng/strata-q4-lite",
 "args": ["--model", "/packs/Qwen4-35B-A3B-Ultra.strata",
          "--ple-gguf", "/ram/Qwen4-35B-A3B-PLE-Q8_0.gguf",
          "--max-ctx", "32768", "--kv", "int8"],
 "cwd": "/work/terminal",
 "tokenizer": "/packs/tokenizer",
 "model_name": "qwen4-35b-a3b-ultra",
 "arch": "qwen4exp_q4_lite",
 "lib_dirs": ["/opt/strata/components/shapes/q4_lite/engine/0.1.74-linux-x86_64-cuda-cuda13"],
 "qwen4_mtp": "/packs/Qwen4-35B-A3B-MTP.strata",
 "qwen4_mtp_mode": "on",
 "drafting": "off",
 "effort": "off",
 "thinking": "off",
 "host": "0.0.0.0",
 "port": 8095,
 "api_key": "none",
 "open_browser": false,
 "gpu": [0, 1],
 "layer_split": "auto",
 "log": "/work/out/engine-ultra-2gpu.log"
}
```

- For Balanced, change the model file and `model_name` (`qwen4-35b-a3b-balanced`).
- For one GPU, use `"gpu": 0` and leave out `layer_split`.
- `tokenizer` is the tokenizer folder that `strata launch` had prepared in its data directory for the pack (`<data dir>/packs/qwen4-35b-a3b-ultra/tokenizer`). The server needs `vocab.json` in that folder.
- The PLE table is on a RAM-backed `emptyDir`, because `strata-q4-lite` reads it with `O_DIRECT` (see [docs/kubernetes-gpu-pod.md](../docs/kubernetes-gpu-pod.md)).

Start the server:

```
cd /work/terminal
/opt/strata/terminal/python/bin/python3 -m serve.server --engine strata \
  --config /work/cfg-ultra-2gpu.json --host 0.0.0.0 --port 8095 --no-api-key --parallel 1
```

The server log then shows the engine command line ending in `--mtp /packs/Qwen4-35B-A3B-MTP.strata --spec 2 --layer-split auto`. The engine log shows the split and the expert placement:

```
layer split across 2 GPUs (auto (by the cards' free memory and the layers' bytes)): CUDA0 runs layers 0-20, CUDA1 runs layers 21-39; the head and the MTP drafter on CUDA1
experts CUDA0 layers 0-20: 5376 in VRAM (12.13 GiB), 0 in pinned host memory (0.00 GiB), ranked by STRP profile; card free before 14.12 GiB
experts CUDA1 layers 21-39: 4864 in VRAM (11.15 GiB), 0 in pinned host memory (0.00 GiB), ranked by STRP profile; card free before 13.78 GiB
experts on the cards: 10240 of 10240 (100.0%), 0 in pinned host memory
```

## 4. Run the engine directly (how the output comparison ran)

```
export LD_LIBRARY_PATH=/opt/strata/components/shapes/q4_lite/engine/0.1.74-linux-x86_64-cuda-cuda13
COMMON="--model /packs/Qwen4-35B-A3B-Ultra.strata --ple-gguf /ram/Qwen4-35B-A3B-PLE-Q8_0.gguf --max-ctx 8192 --kv int8"

# greedy token ids for one prompt (a file of token ids), 64 tokens
/eng/strata-q4-lite $COMMON --ids-file p1.txt --gen 64 --layer-split auto

# MTP on vs off for a list of prompts: prints IDENTICAL / DIFFERENT per prompt and a SUMMARY line
/eng/strata-q4-lite $COMMON --prompts prompts.txt --gen 64 --mtp /packs/Qwen4-35B-A3B-MTP.strata --spec 2 --layer-split auto
```

Run the same commands with the unmodified build and without `--layer-split` for the single-GPU reference. Set `STRATA_Q4_NO_PACK=1` to compare without the packed S8 copies (see [docs/layer-split.md](../docs/layer-split.md#packed-expert-copies)).

## Options

| Option | Meaning |
|---|---|
| `--layer-split auto` | Pick the cut from the cards' free memory and the layers' sizes. All PLE layers stay on one card |
| `--layer-split K` | The second card starts at layer K. With more cards: `K1,K2,...` |
| `--devices 0,1` | The cards of the split, first to last. Default: all visible cards |
| `--vram-budget GB` | On a split this applies per card |

On a split the elastic tier is off; each card's experts are placed once at start.

## License

The patches modify Strata, which is MIT-licensed: Copyright (c) 2026 Niko1221 and the Strata contributors. See [`LICENSE`](../LICENSE).
