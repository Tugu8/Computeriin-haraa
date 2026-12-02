"""Үр дүнгийн дүрслэл: colormap харьцуулалт, алдааны тохиолдлууд, загваруудын нэгдсэн хүснэгт.

    python -m src.run_inference
    python -m src.evaluate
    python -m src.visualize
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.depth import MODEL_TYPES, normalize_depth, read_image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FAILURES = ["mirror", "glass_facade", "water", "mural", "fence", "branches"]
COLORS = ["#6a3d9a", "#b15928", "#33a02c"]


def load_pair(name, model):
    disp = np.load(RES / "depth_npy" / f"{name}_{model}.npy").astype(np.float32)
    return read_image(ROOT / "data" / "images" / f"{name}.jpg"), normalize_depth(disp)


def image_grid(names, columns, out, width=3.4, height=2.4):
    """columns: (гарчиг, зураг буцаах функц, cmap) гурвалын жагсаалт."""
    fig, axes = plt.subplots(len(names), len(columns),
                             figsize=(width * len(columns), height * len(names)), squeeze=False)
    for r, name in enumerate(names):
        for c, (title, get, cmap) in enumerate(columns):
            ax = axes[r, c]
            ax.imshow(get(name), cmap=cmap)
            ax.set_xticks([])
            ax.set_yticks([])
            if r == 0:
                ax.set_title(title)
            if c == 0:
                ax.set_ylabel(name)
    fig.tight_layout()
    fig.savefig(out, dpi=100)
    plt.close(fig)


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return {r["model"]: r for r in csv.DictReader(f)}


def model_summary():
    """Хурд болон NYU-ийн нарийвчлалыг нэг хүснэгт, нэг зурагт нэгтгэнэ."""
    speed, nyu = read_csv(RES / "speed_benchmark.csv"), read_csv(RES / "nyu_metrics.csv")
    with open(RES / "model_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "params_M", "sec_per_image", "device", "AbsRel", "RMSE", "delta1"])
        for m in MODEL_TYPES:
            w.writerow([m, *(speed[m][k] for k in ("params_M", "sec_per_image", "device")),
                        *(nyu[m][k] for k in ("AbsRel", "RMSE", "delta1"))])

    panels = [("Нэг зурагт зарцуулах хугацаа, с", speed, "sec_per_image", "{:.2f}"),
              ("AbsRel (бага нь сайн)", nyu, "AbsRel", "{:.3f}"),
              ("δ < 1.25 (их нь сайн)", nyu, "delta1", "{:.3f}")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    for ax, (title, data, key, fmt) in zip(axes, panels):
        vals = [float(data[m][key]) for m in MODEL_TYPES]
        bars = ax.bar(MODEL_TYPES, vals, color=COLORS)
        ax.bar_label(bars, [fmt.format(v) for v in vals], padding=2)
        ax.set_title(title, fontsize=11)
        ax.margins(y=0.15)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RES / "model_comparison.png", dpi=110)
    plt.close(fig)


def main():
    def rgb(name):
        return load_pair(name, MODEL_TYPES[0])[0]

    def depth(model):
        return lambda name: load_pair(name, model)[1]

    image_grid(["person", "ger", "library"],
               [("Оролт", rgb, None), ("inferno", depth("DPT_Large"), "inferno"),
                ("magma", depth("DPT_Large"), "magma"), ("gray", depth("DPT_Large"), "gray")],
               RES / "colormaps.png")
    image_grid(FAILURES,
               [("Оролт", rgb, None)] + [(m, depth(m), "inferno") for m in MODEL_TYPES],
               RES / "failure_cases.png")
    model_summary()
    print("Хадгалсан:", RES)


if __name__ == "__main__":
    main()
