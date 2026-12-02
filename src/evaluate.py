"""NYU Depth V2-ийн дээж дээр MiDaS загваруудыг тоон үзүүлэлтээр үнэлнэ.

    python -m src.fetch_nyu --n 30      # эхлээд дээжээ татна
    python -m src.evaluate              # таамаглал + үзүүлэлт + зураг

MiDaS нь масштаб (s), шилжилт (t) нь тодорхойгүй inverse depth гаргадаг. Тиймээс
өгүүллийн адил зураг бүрт s, t-г inverse depth (1/метр) дээр хамгийн бага
квадратын аргаар олж тааруулаад, дараа нь метр рүү шилжүүлж үзүүлэлтээ тооцно.
"""
import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.depth import MODEL_TYPES, load_model, predict_depth

ROOT = Path(__file__).resolve().parents[1]
MAX_DEPTH = 10.0  # NYU-д хэрэглэдэг дээд хязгаар (метр)
BASELINE = "Тогтмол гүн"


def load_sample(path):
    z = np.load(path)
    return z["rgb"], z["depth"].astype(np.float64), z["raw"].astype(np.float64)


def valid_mask(gt, raw):
    """Мэдрэгч бодитоор хэмжсэн пикселүүд, зургийн ирмэгийг Eigen crop-оор хасна."""
    mask = (raw > 0) & (gt > 1e-3) & (gt < MAX_DEPTH)
    crop = np.zeros_like(mask)
    crop[45:471, 41:601] = True
    return mask & crop


def align_scale_shift(pred, gt, mask):
    """min_{s,t} sum (s*pred + t - 1/gt)^2 бодлогын шийд."""
    p, target = pred[mask].astype(np.float64), 1.0 / gt[mask]
    p_mean, t_mean = p.mean(), target.mean()
    var = ((p - p_mean) ** 2).mean()
    s = ((p - p_mean) * (target - t_mean)).mean() / var if var > 1e-12 else 0.0
    return s, t_mean - s * p_mean


def to_metric(pred, s, t):
    """Тааруулсан inverse depth-ийг метр болгоно (MAX_DEPTH-ээс хол бол таслана)."""
    disp = np.maximum(s * pred.astype(np.float64) + t, 1.0 / MAX_DEPTH)
    return 1.0 / disp


def compute_metrics(depth, gt, mask):
    d, g = depth[mask], gt[mask]
    ratio = np.maximum(d / g, g / d)
    return {
        "AbsRel": float(np.mean(np.abs(d - g) / g)),
        "RMSE": float(np.sqrt(np.mean((d - g) ** 2))),
        "delta1": float(np.mean(ratio < 1.25)),
    }


def get_predictions(model_type, paths, cache_dir):
    """Таамаглалыг кэшлэнэ. Дутуу байгаа үед л загварыг ачаална."""
    out_dir = cache_dir / model_type
    out_dir.mkdir(parents=True, exist_ok=True)
    missing = [p for p in paths if not (out_dir / f"{p.stem}.npy").exists()]
    if missing:
        model, transform, device = load_model(model_type)
        for k, p in enumerate(missing, 1):
            pred = predict_depth(model, transform, load_sample(p)[0], device)
            np.save(out_dir / f"{p.stem}.npy", pred)
            print(f"  {model_type} {k}/{len(missing)}", flush=True)
        del model
    return {p.stem: np.load(out_dir / f"{p.stem}.npy") for p in paths}


def plot_examples(chosen, samples, aligned, rows, out):
    """Хамгийн сайн, дундаж, хамгийн муу зургуудыг үнэн утгатай нь зэрэгцүүлнэ."""
    models = list(aligned)
    fig, axes = plt.subplots(len(chosen), 2 + 2 * len(models),
                             figsize=(2.5 * (2 + 2 * len(models)), 2.1 * len(chosen)))
    for r, (label, name) in enumerate(chosen):
        rgb, gt, raw = samples[name]
        mask = valid_mask(gt, raw)
        vmin, vmax = np.percentile(gt[mask], [1, 99])
        ax = axes[r]
        ax[0].imshow(rgb)
        ax[0].set_ylabel(label, fontsize=10)
        ax[1].imshow(np.where(mask, gt, np.nan), cmap="magma_r", vmin=vmin, vmax=vmax)
        for k, m in enumerate(models):
            d = aligned[m][name]
            err = np.where(mask, np.abs(d - gt) / gt, np.nan)
            ax[2 + 2 * k].imshow(d, cmap="magma_r", vmin=vmin, vmax=vmax)
            im = ax[3 + 2 * k].imshow(err, cmap="Reds", vmin=0, vmax=0.4)
            score = next(x["AbsRel"] for x in rows if x["model"] == m and x["image"] == name)
            ax[3 + 2 * k].set_xlabel(f"AbsRel {score:.3f}", fontsize=9)
            if r == 0:
                ax[2 + 2 * k].set_title(m, fontsize=10)
                ax[3 + 2 * k].set_title("харьцангуй алдаа", fontsize=10)
        if r == 0:
            ax[0].set_title("Оролт", fontsize=10)
            ax[1].set_title("Бодит гүн", fontsize=10)
    for a in axes.ravel():
        a.set_xticks([])
        a.set_yticks([])
    fig.tight_layout(rect=(0, 0, 0.95, 1))
    cax = fig.add_axes((0.958, 0.15, 0.008, 0.7))
    fig.colorbar(im, cax=cax).ax.tick_params(labelsize=8)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "nyu")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    ap.add_argument("--models", nargs="+", default=MODEL_TYPES, choices=MODEL_TYPES)
    args = ap.parse_args()

    paths = sorted(args.data.glob("nyu_*.npz"))
    if not paths:
        raise SystemExit("NYU дээж алга. Эхлээд: python -m src.fetch_nyu --n 30")
    samples = {p.stem: load_sample(p) for p in paths}

    rows, aligned = [], {}
    # Харьцуулах суурь: зураг бүрт хамгийн тохирох ганц тогтмол гүн
    preds_by_model = {BASELINE: {n: np.zeros(s[1].shape) for n, s in samples.items()}}
    for m in args.models:
        print(f"== {m}", flush=True)
        preds_by_model[m] = get_predictions(m, paths, args.data / "pred")

    for m, preds in preds_by_model.items():
        aligned[m] = {}
        for name, (_, gt, raw) in samples.items():
            mask = valid_mask(gt, raw)
            s, t = align_scale_shift(preds[name], gt, mask)
            depth = to_metric(preds[name], s, t)
            aligned[m][name] = depth.astype(np.float32)
            rows.append({"model": m, "image": name, **compute_metrics(depth, gt, mask)})
    aligned.pop(BASELINE)

    args.out.mkdir(parents=True, exist_ok=True)
    keys = ["AbsRel", "RMSE", "delta1"]
    with open(args.out / "nyu_per_image.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "image", *keys])
        w.writerows([r["model"], r["image"], *(f"{r[k]:.4f}" for k in keys)] for r in rows)

    with open(args.out / "nyu_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "images", *keys])
        print(f"\n{'загвар':14s}" + "".join(f"{k:>9s}" for k in keys))
        for m in preds_by_model:
            mean = [np.mean([r[k] for r in rows if r["model"] == m]) for k in keys]
            w.writerow([m, len(samples), *(f"{v:.4f}" for v in mean)])
            print(f"{m:14s}" + "".join(f"{v:9.4f}" for v in mean))

    # Жишээг гурван загварын дундаж AbsRel-ээр эрэмбэлж сонгоно
    order = sorted(samples, key=lambda n: np.mean(
        [r["AbsRel"] for r in rows if r["image"] == n and r["model"] != BASELINE]))
    chosen = [("Хамгийн сайн", order[0]), ("Дундаж", order[len(order) // 2]),
              ("Хамгийн муу", order[-1])]
    plot_examples(chosen, samples, aligned, rows, args.out / "nyu_examples.png")
    print("Жишээ:", chosen)


if __name__ == "__main__":
    main()
