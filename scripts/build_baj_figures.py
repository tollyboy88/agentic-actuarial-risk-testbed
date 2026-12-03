from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "baj_final"
if not (OUTPUT / "runs.parquet").exists() or not (OUTPUT / "stage_metrics.parquet").exists():
    # Frozen NAAJ outputs are numerically identical and remain committed as an audit trail.
    # This fallback lets CI rebuild BAJ artwork without rerunning the full experiment.
    OUTPUT = ROOT / "outputs" / "naaj_final"
REVIEW = ROOT / "outputs" / "reviewer_revision" / "tables"
DEST = ROOT / "papers" / "paper1_baj" / "figures"


def _save(fig: plt.Figure, number: int) -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(DEST / f"Figure_{number}.png", dpi=180, bbox_inches="tight")
    fig.savefig(
        DEST / f"Figure_{number}.tiff",
        dpi=900,
        bbox_inches="tight",
        pil_kwargs={"compression": "tiff_lzw"},
    )
    plt.close(fig)


def _architecture() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.set_axis_off()
    stages = [
        "S1\nIngest", "S2\nReconcile", "S3\nSegment",
        "S4\nModel", "S5\nSelect", "S6\nNarrate",
    ]
    xs = np.linspace(0.08, 0.92, len(stages))
    y = 0.58
    for i, (x, label) in enumerate(zip(xs, stages)):
        box = FancyBboxPatch(
            (x - 0.06, y - 0.08), 0.12, 0.16,
            boxstyle="round,pad=0.01,rounding_size=0.02",
            fill=False, linewidth=1.4,
        )
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center", fontsize=9)
        if i < len(stages) - 1:
            ax.annotate("", xy=(xs[i + 1] - 0.065, y), xytext=(x + 0.065, y),
                        arrowprops={"arrowstyle": "->", "lw": 1.2})
    ax.text(
        0.5, 0.87,
        "Defined fault injection (data, semantics, tools, judgement, hand-offs, context, untrusted content)",
        ha="center", va="center", fontsize=10,
    )
    ax.annotate("", xy=(0.5, 0.69), xytext=(0.5, 0.82),
                arrowprops={"arrowstyle": "->", "lw": 1.2})
    ax.text(
        0.5, 0.30,
        "Control evidence: detect -> restore clean state -> replay -> measure residual paired error",
        ha="center", va="center", fontsize=10,
    )
    ax.annotate("", xy=(0.5, 0.39), xytext=(0.5, 0.49),
                arrowprops={"arrowstyle": "->", "lw": 1.2})
    ax.text(
        0.5, 0.10,
        "Practitioner decision pack: sensitivity, ablation, limitations, monitoring and documented decision",
        ha="center", va="center", fontsize=10,
    )
    ax.annotate("", xy=(0.5, 0.17), xytext=(0.5, 0.24),
                arrowprops={"arrowstyle": "->", "lw": 1.2})
    _save(fig, 1)


def _stage_propagation() -> None:
    stages = pd.read_parquet(OUTPUT / "stage_metrics.parquet")
    frame = stages.loc[stages["fault_type"] != "CONTROL"].copy()
    frame["display_amplification"] = frame["amplification_from_injection"].clip(upper=100)
    summary = frame.groupby(["stage_order", "topology"])["display_amplification"].median().reset_index()
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for topology, group in summary.groupby("topology"):
        group = group.sort_values("stage_order")
        ax.plot(group["stage_order"], group["display_amplification"], marker="o", label=topology)
    ax.set_xticks(range(1, 7), [f"S{i}" for i in range(1, 7)])
    ax.set_xlabel("Workflow stage")
    ax.set_ylabel("Median amplification (capped at 100 for display)")
    ax.legend(fontsize=7, ncol=2)
    _save(fig, 2)


def _detection_heatmap() -> None:
    runs = pd.read_parquet(OUTPUT / "runs.parquet")
    frame = runs.loc[runs["fault_type"] != "CONTROL"].copy()
    heat = frame.pivot_table(
        index="fault_type", columns="injection_stage", values="detected", aggfunc="mean"
    )
    fig, ax = plt.subplots(figsize=(8.5, 5))
    image = ax.imshow(heat.to_numpy(), vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(heat.columns)), heat.columns, rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(heat.index)), heat.index, fontsize=8)
    for i in range(len(heat.index)):
        for j in range(len(heat.columns)):
            value = heat.iloc[i, j]
            if pd.notna(value):
                ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=7)
    ax.set_xlabel("Injection stage")
    ax.set_ylabel("Fault type")
    fig.colorbar(image, ax=ax, label="Detection rate")
    _save(fig, 3)


def _clrd_validation() -> None:
    frame = pd.read_csv(REVIEW / "clrd_retrospective_validation.csv")
    methods = ["chain_ladder", "bornhuetter_ferguson", "latest_paid"]
    frame = frame.loc[frame["method"].isin(methods)].copy()
    pivot = frame.pivot(index="lob", columns="method", values="absolute_percentage_error")
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(pivot.index))
    width = 0.24
    for k, method in enumerate(methods):
        ax.bar(x + (k - 1) * width, pivot[method] * 100, width, label=method.replace("_", " ").title())
    ax.set_xticks(x, pivot.index, rotation=30, ha="right")
    ax.set_ylabel("Absolute percentage error (%)")
    ax.legend(fontsize=8)
    _save(fig, 6)


def _detection_sensitivity() -> None:
    frame = pd.read_csv(REVIEW / "detection_sensitivity.csv")
    selected = ["T1_LINEAR", "T2_VALIDATOR", "T3_SUPERVISOR"]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for topology in selected:
        g = frame.loc[frame["topology"] == topology].sort_values("detection_scale")
        if g.empty:
            continue
        y = g["detection_rate"].to_numpy()
        low = g["detection_ci_low"].to_numpy()
        high = g["detection_ci_high"].to_numpy()
        ax.errorbar(g["detection_scale"], y, yerr=[y - low, high - y], marker="o", capsize=3, label=topology)
    ax.set_xlabel("Detection probability scale")
    ax.set_ylabel("Detection rate")
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=8)
    _save(fig, 4)


def _ablation() -> None:
    frame = pd.read_csv(REVIEW / "control_ablation.csv")
    frame = frame.sort_values("unresolved_failure_rate")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(frame["scenario"], frame["unresolved_failure_rate"] * 100)
    ax.set_xlabel("Unresolved material failure rate (%)")
    ax.set_ylabel("")
    _save(fig, 7)


def _ranking() -> None:
    frame = pd.read_csv(REVIEW / "ranking_stability.csv")
    share = "share_best_var" if "share_best_var" in frame.columns else "share_best"
    frame = frame.sort_values(share, ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(frame["topology"], frame[share] * 100)
    ax.set_ylabel("Share of 135 scenarios with lowest VaR (%)")
    ax.tick_params(axis="x", rotation=25)
    _save(fig, 5)


def main() -> None:
    _architecture()
    _stage_propagation()
    _detection_heatmap()
    _clrd_validation()
    _detection_sensitivity()
    _ablation()
    _ranking()
    print(DEST)


if __name__ == "__main__":
    main()
