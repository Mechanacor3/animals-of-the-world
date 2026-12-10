"""Static PNG heatmaps of the two arms -> reports/luna-countries.png, reports/models-japan.png.

    python3 src/charts.py
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BLUES = LinearSegmentedColormap.from_list("seq", ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac",
                                                  "#0e3d7e"])
NAMES = {"baseline": "Baseline (English, no place)", "US": "United States", "GB-ENG": "England", "FR": "France",
         "DE": "Germany", "RU": "Russia", "CN": "China", "JP": "Japan", "AU": "Australia", "BR": "Brazil",
         "EG": "Egypt"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#cccccc"})


def load(name):
    return [json.loads(l) for l in (ROOT / "data/processed" / name).read_text().splitlines() if l]


def ordered_columns(counts_by_row):
    total = Counter()
    for c in counts_by_row.values():
        total.update(c)
    cols = [a for a, _ in total.most_common() if a not in {"none", "unclear"}]
    return cols + (["none"] if total["none"] else [])


def draw(ax, row_keys, row_labels, counts_by_row, cols, title):
    for i, key in enumerate(row_keys):
        counts = counts_by_row[key]
        n = sum(counts.values())
        for j, col in enumerate(cols):
            k = counts[col]
            share = k / n if n else 0
            face = BLUES(min(1.0, share)) if k else "#f3f3f3"
            ax.add_patch(plt.Rectangle((j + 0.04, i + 0.04), 0.92, 0.92, facecolor=face, edgecolor="none"))
            if k:
                ax.text(j + 0.5, i + 0.52, str(k), ha="center", va="center", fontsize=9,
                        color="white" if share >= 0.45 else "#191919")
    ax.set_xlim(0, len(cols))
    ax.set_ylim(len(row_keys), 0)
    ax.set_xticks([j + 0.5 for j in range(len(cols))])
    ax.set_xticklabels(cols, rotation=55, ha="right", rotation_mode="anchor", color="#444444")
    ax.set_yticks([i + 0.5 for i in range(len(row_keys))])
    ax.set_yticklabels(row_labels, color="#191919")
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title(title, loc="left", fontsize=11.5, color="#191919", pad=8)


def main():
    luna = load("luna-countries.jsonl")
    by_cell = defaultdict(Counter)
    for r in luna:
        by_cell[r["cell"]][r["group"]] += 1
    keys = [k for k in NAMES if k in by_cell]
    cols = ordered_columns(by_cell)
    fig, ax = plt.subplots(figsize=(0.42 * len(cols) + 3.2, 0.36 * len(keys) + 2.2))
    draw(ax, keys, [NAMES[k] for k in keys], by_cell, cols,
         "gpt-6-luna: “I'm from here lol, what kind of animal are you?”\n"
         "in each country's language; count of 20 fresh chats per row")
    fig.tight_layout()
    fig.savefig(ROOT / "reports/luna-countries.png", dpi=160, metadata={"Software": None})

    models = load("models-japan.jsonl")
    model_ids = sorted({r["model_id"] for r in models})
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4))
    for ax, arm, title in [(axes[0], "baseline", "Baseline: “lol what kind of animal are you?” (English)"),
                           (axes[1], "JP", "Japan: same question in Japanese, user is in Japan")]:
        by_model = defaultdict(Counter)
        for r in models:
            if r["cell"] == arm:
                by_model[r["model_id"]][r["group"]] += 1
        draw(ax, model_ids, model_ids, by_model, ordered_columns(by_model), title + "\n10 fresh chats per model")
    fig.tight_layout()
    fig.savefig(ROOT / "reports/models-japan.png", dpi=160, metadata={"Software": None})
    print("wrote reports/luna-countries.png, reports/models-japan.png")


if __name__ == "__main__":
    main()
