#!/usr/bin/env python3
"""Figures for qwen4-strata-2gpu_rtx4060ti16gb.

All numbers are copied from results/ (2026-12-05, Strata 0.2.27, 2 x RTX 4060 Ti 16 GB).
One run per point. "stock": the official engine package; "unmodified": our build of the
same upstream source without the patch; "patched": our build with patches/.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "figs"

# colour per configuration (kept the same in every figure)
C_GGUF = "#1f77b4"
C_COMPACT = "#7f7f7f"
C_BAL = "#2ca02c"
C_ULTRA = "#d62728"
C_1GPU = "#c7c7c7"

# ---------------------------------------------------------------- data
conc = [1, 2, 4, 8, 16]
tps = {
    "GGUF UD-Q4_K_XL, 2 GPUs (stock)": [90.14, 104.22, 154.23, 200.07, 184.82],
    "Compact pack, 1 GPU (stock)": [82.56, 82.25, 82.28, 82.65, 82.43],
    "Balanced pack, 2 GPUs (patched)": [76.76, 77.39, 76.65, 77.25, 77.21],
    "Ultra pack, 2 GPUs (patched)": [64.05, 63.73, 64.03, 64.17, 63.77],
}
ttft_ms = {
    "GGUF UD-Q4_K_XL, 2 GPUs (stock)": [255.9, 249.6, 263.3, 301.8, 408.5],
    "Compact pack, 1 GPU (stock)": [192.1, 2462.0, 7090.4, 16921.2, 29565.3],
    "Balanced pack, 2 GPUs (patched)": [203.0, 2620.8, 7718.7, 18735.7, 30224.1],
    "Ultra pack, 2 GPUs (patched)": [212.2, 2987.5, 9162.2, 19740.5, 37995.6],
}
colors = {
    "GGUF UD-Q4_K_XL, 2 GPUs (stock)": C_GGUF,
    "Compact pack, 1 GPU (stock)": C_COMPACT,
    "Balanced pack, 2 GPUs (patched)": C_BAL,
    "Ultra pack, 2 GPUs (patched)": C_ULTRA,
}
markers = {
    "GGUF UD-Q4_K_XL, 2 GPUs (stock)": "o",
    "Compact pack, 1 GPU (stock)": "s",
    "Balanced pack, 2 GPUs (patched)": "^",
    "Ultra pack, 2 GPUs (patched)": "D",
}


def fig_summary():
    """Left: output tok/s at concurrency 1. Right: JamC-QA accuracy."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2))

    names = [
        "GGUF UD-Q4_K_XL\n2 GPUs (stock)",
        "Compact pack\n1 GPU (stock)",
        "Balanced pack\n2 GPUs (patched)",
        "Ultra pack\n2 GPUs (patched)",
        "Balanced pack\n1 GPU (unmodified)",
        "Ultra pack\n1 GPU (unmodified)",
    ]
    vals = [90.14, 82.56, 76.76, 64.05, 32.00, 19.91]
    cols = [C_GGUF, C_COMPACT, C_BAL, C_ULTRA, C_1GPU, C_1GPU]
    edge = ["none", "none", "none", "none", C_BAL, C_ULTRA]
    y = list(range(len(names)))[::-1]
    bars = ax1.barh(y, vals, color=cols, edgecolor=edge, linewidth=1.8, height=0.62)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=9.5)
    ax1.set_xlim(0, 108)
    ax1.set_xlabel("Output tokens/s at concurrency 1 (ShareGPT, 200 requests)")
    ax1.set_title("Speed, one user")
    for b, v in zip(bars, vals):
        ax1.text(v + 1.5, b.get_y() + b.get_height() / 2, f"{v:.2f}", va="center", fontsize=10)
    # 2-GPU gain notes, placed in the empty area right of the short 1-GPU bars
    ax1.text(46, y[4], "2 GPUs: 2.4x", va="center", fontsize=9.5, color=C_BAL)
    ax1.text(34, y[5], "2 GPUs: 3.2x", va="center", fontsize=9.5, color=C_ULTRA)
    ax1.grid(axis="x", alpha=0.3)
    ax1.set_axisbelow(True)

    qnames = [
        "Ultra pack\n2 GPUs",
        "Balanced pack\n2 GPUs",
        "GGUF UD-Q4_K_XL\n2 GPUs",
        "Compact pack\n1 GPU",
    ]
    qvals = [54.79, 53.92, 53.66, 49.98]
    qcols = [C_ULTRA, C_BAL, C_GGUF, C_COMPACT]
    x = list(range(len(qnames)))
    qb = ax2.bar(x, qvals, color=qcols, width=0.6)
    ax2.set_xticks(x)
    ax2.set_xticklabels(qnames, fontsize=9.5)
    ax2.set_ylim(46, 58.5)
    ax2.set_ylabel("JamC-QA accuracy, % (2,309 questions, 3-shot)")
    ax2.set_title("Japanese knowledge (JamC-QA)")
    for b, v in zip(qb, qvals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.2f}", ha="center", fontsize=10)
    ax2.text(
        0.98,
        0.97,
        "Compact differs from the other three (McNemar p < 0.001).\n"
        "No significant difference among the other three.\n"
        "Axis starts at 46 %.",
        transform=ax2.transAxes,
        ha="right",
        va="top",
        fontsize=8.8,
        bbox=dict(boxstyle="round", facecolor="white", edgecolor="#bbbbbb"),
    )
    ax2.grid(axis="y", alpha=0.3)
    ax2.set_axisbelow(True)

    fig.suptitle(
        "Qwen4-35B-A3B on 2 x RTX 4060 Ti 16 GB, Strata 0.2.27 (one run per point)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(f"{OUT}/fig1_summary.png", dpi=150)
    plt.close(fig)


def fig_concurrency():
    """Left: total output tok/s vs concurrency. Right: median TTFT (log)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2))
    for name, ys in tps.items():
        ax1.plot(conc, ys, marker=markers[name], color=colors[name], label=name, linewidth=2)
    ax1.set_xscale("log", base=2)
    ax1.set_xticks(conc)
    ax1.set_xticklabels([str(c) for c in conc])
    ax1.set_ylim(0, 250)
    ax1.set_xlabel("Concurrent requests (1-4: personal use, 8-16: a small team)")
    ax1.set_ylabel("Total output tokens/s")
    ax1.set_title("Throughput")
    ax1.grid(alpha=0.3)
    ax1.legend(loc="upper left", fontsize=9, framealpha=0.95)

    for name, ys in ttft_ms.items():
        ax2.plot(conc, [v / 1000 for v in ys], marker=markers[name], color=colors[name], label=name, linewidth=2)
    ax2.set_xscale("log", base=2)
    ax2.set_yscale("log")
    ax2.set_xticks(conc)
    ax2.set_xticklabels([str(c) for c in conc])
    ax2.set_ylim(0.1, 100)
    ax2.set_yticks([0.1, 1, 10, 100])
    ax2.set_yticklabels(["0.1", "1", "10", "100"])
    ax2.set_xlabel("Concurrent requests (1-4: personal use, 8-16: a small team)")
    ax2.set_ylabel("Median time to first token, s (log scale)")
    ax2.set_title("Waiting time (same colours as the left panel)")
    ax2.grid(alpha=0.3, which="both")

    fig.suptitle(
        "Concurrency sweep: the pack engine serves one request at a time",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(f"{OUT}/fig2_concurrency.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    fig_summary()
    fig_concurrency()
    print("ok")
