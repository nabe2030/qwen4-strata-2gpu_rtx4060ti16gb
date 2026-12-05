# Running Strata in a Kubernetes GPU pod

All measurements in this repository ran in a GPU pod with the official image `ghcr.io/niko1221/strata:0.2.27-cuda13`. The cluster ran Kubernetes v1.35 with the NVIDIA GPU Operator, and the pod requested `nvidia.com/gpu: 2`. Example manifests are in [`k8s/`](../k8s/): [`strata-pod.yaml`](../k8s/strata-pod.yaml) for the stock image and [`strata-pod-patched-engine.yaml`](../k8s/strata-pod-patched-engine.yaml) for the patched engine.

## Pod settings that mattered

| Setting | Why |
|---|---|
| No memory or CPU limits on the pod | Strata plans with the host's RAM for experts and the PLE table. Strata's Docker instructions say not to put a memory limit on the container |
| `/dev/shm` as an `emptyDir` with `medium: Memory` | The pod default is 64 MB |
| `IPC_LOCK` capability, container running as root | The container inherits an 8 MiB `memlock` limit from containerd, and Kubernetes has no per-pod ulimit. Strata locks the PLE table and the RAM-side weights with `mlock` for speed. The capability lifts the limit, but only for root: with a non-root user the effective capability set was empty |
| PLE table on a RAM-backed `emptyDir` | `strata-q4-lite` reads the PLE table with `O_DIRECT`, so the page cache does not help even with plenty of free RAM. A file on tmpfs stays in RAM (kernel 6.8 accepts `O_DIRECT` on tmpfs). The GGUF engine places its own PLE table in locked RAM and does not need this |
| Models on a filesystem other than the one that holds the container images | The kubelet evicts pods when the image filesystem drops below 15 % free (default `imagefs.available`). Model files are large enough to reach that line; it happened to us once |

## A patched engine in the official image

According to the 0.2.27 server code, the server checks the SHA-256 of the engine component files at every start, so a binary overwritten in place would be refused. We did not try that. We instead:

- mounted our build at a separate path and set the run config's `exe` to that absolute path;
- pointed `lib_dirs` at the official engine folder for the CUDA runtime;
- started the server directly with `python -m serve.server --engine strata --config ...`, from the patched `terminal/` folder.

Steps and the run config: [patches/README.md](../patches/README.md#3-run-through-the-strata-server-how-the-benchmarks-ran).

## Without containers

We did not run Qwen4 outside a pod. This is what should differ in principle, not a tested recipe.

- The `/dev/shm` size, the `IPC_LOCK` capability and the eviction threshold are container or Kubernetes matters and do not apply.
- The `memlock` limit can still apply. Check `ulimit -l`. Strata's Docker instructions use `--ulimit memlock=-1:-1`.
- The PLE table is read with `O_DIRECT` in the same way, so the tmpfs placement still applies if you want the table in RAM.
