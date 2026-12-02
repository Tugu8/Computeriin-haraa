"""Depth map-ийн хоёр хэрэглээ: 3D point cloud болон арын фон бүдгэрүүлэх (bokeh).

    python -m src.run_inference         # эхлээд results/depth_npy-г үүсгэнэ
    python -m src.applications          # results/applications/ руу хадгална
"""
import argparse
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.depth import depth_to_color, normalize_depth, read_image

ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- point cloud
def relative_to_depth(disp, near=1.0, far=10.0):
    """Relative inverse depth-ийг *таамагласан* [near, far] муж руу шилжүүлнэ.

    MiDaS масштаб, шилжилтийг мэддэггүй тул near/far-ыг бид өөрсдөө сонгоно.
    Гарсан хэлбэр ойролцоо бөгөөд метрийн бодит хэмжээс биш.
    """
    # Зургийн захад гардаг цөөн хэт бага утга тэнгэрийг "ойртуулдаг" тул
    # хамгийн бага утгын оронд 2 дахь перцентилийг far гэж авна
    lo, hi = np.percentile(disp, 2), disp.max()
    d = np.clip((disp - lo) / (hi - lo + 1e-8), 0, 1)
    return 1.0 / (d * (1.0 / near - 1.0 / far) + 1.0 / far)


def backproject(depth, rgb, fov_deg=60.0, step=1, max_depth=None):
    """Pinhole камерын загвараар пиксел бүрийг 3D цэг болгоно. X баруун, Y доош, Z урагш."""
    h, w = depth.shape
    f = 0.5 * w / np.tan(np.radians(fov_deg) / 2)
    v, u = np.mgrid[0:h:step, 0:w:step]
    z = depth[::step, ::step].astype(np.float64)
    pts = np.stack([(u - w / 2) * z / f, (v - h / 2) * z / f, z], axis=-1).reshape(-1, 3)
    col = rgb[::step, ::step].reshape(-1, 3)
    if max_depth is not None:
        keep = pts[:, 2] < max_depth
        pts, col = pts[keep], col[keep]
    return pts, col


def save_ply(path, pts, col):
    """MeshLab, CloudCompare, Open3D зэргээр нээж болох binary PLY файл."""
    v = np.empty(len(pts), dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
                                  ("red", "u1"), ("green", "u1"), ("blue", "u1")])
    v["x"], v["y"], v["z"] = pts[:, 0], -pts[:, 1], -pts[:, 2]  # Y дээш, камер -Z рүү харна
    v["red"], v["green"], v["blue"] = col.T
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(v)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
    with open(path, "wb") as f:
        f.write(header.encode("ascii"))
        f.write(v.tobytes())


def plot_point_cloud(rgb, disp, out, title, near=1.0, far=10.0, keep=0.9):
    depth = relative_to_depth(disp, near, far)
    # Тэнгэр мэт хамгийн хол цэгүүд зургийг эвдэх тул 0.9*far-аас холыг хасна
    pts, col = backproject(depth, rgb, step=4, max_depth=keep * far)
    fig = plt.figure(figsize=(15, 4.8))
    ax = fig.add_axes((0.01, 0.05, 0.31, 0.85))
    ax.imshow(rgb)
    ax.set_title(title)
    ax.axis("off")
    for k, (elev, azim, name) in enumerate([(18, -60, "Хажуугаас"), (75, -90, "Дээрээс")]):
        ax = fig.add_axes((0.33 + 0.33 * k, 0.0, 0.33, 0.9), projection="3d")
        ax.scatter(pts[:, 0], pts[:, 2], -pts[:, 1], c=col / 255.0, s=1.2, linewidths=0)
        ax.set_box_aspect(np.maximum(np.ptp(pts[:, [0, 2, 1]], axis=0), 1e-3), zoom=1.45)
        ax.view_init(elev, azim)
        ax.set_title(name)
        ax.set_axis_off()
    fig.savefig(out, dpi=110)
    plt.close(fig)


# ---------------------------------------------------------------------- bokeh
def bokeh(rgb, disp, focus_xy, max_sigma=None, tolerance=0.08, falloff=0.35, levels=6):
    """Фокусын цэгтэй ижил гүнд байгаа хэсгийг тод үлдээж, бусдыг нь бүдгэрүүлнэ.

    focus_xy  : фокуслах цэг, (x, y) нь [0, 1] муж дахь харьцангуй координат
    tolerance : фокусаас энэ хэмжээгээр зөрсөн гүнийг тод хэвээр үлдээнэ
    falloff   : үүнээс цааш бүдгэрэл хамгийн их утгадаа хүрэх зай
    """
    h, w = disp.shape
    d = normalize_depth(disp)
    x, y = int(focus_xy[0] * (w - 1)), int(focus_xy[1] * (h - 1))
    r = max(2, min(h, w) // 100)
    focus = np.median(d[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1])
    coc = np.clip((np.abs(d - focus) - tolerance) / falloff, 0, 1).astype(np.float32)

    max_sigma = max_sigma or 0.012 * max(h, w)
    img = rgb.astype(np.float32)
    # Жинтэй blur: тод объектын өнгө арын фон руу нэвчиж "гэрэлтэх" эффектийг багасгана
    weight = coc + 1e-3
    stack = [img]
    for sigma in np.linspace(0, max_sigma, levels)[1:]:
        num = cv2.GaussianBlur(img * weight[..., None], (0, 0), float(sigma))
        den = cv2.GaussianBlur(weight, (0, 0), float(sigma))
        stack.append(num / den[..., None])
    stack = np.stack(stack)

    # Пиксел бүрт coc-д нь тохирох хоёр түвшний хооронд шугаман интерполяци хийнэ
    pos = coc * (levels - 1)
    lo = np.minimum(pos.astype(int), levels - 2)
    a = (pos - lo)[..., None]
    yy, xx = np.mgrid[0:h, 0:w]
    out = stack[lo, yy, xx] * (1 - a) + stack[lo + 1, yy, xx] * a
    return np.clip(out, 0, 255).round().astype(np.uint8), (x, y)


def plot_bokeh(cases, load, out):
    fig, axes = plt.subplots(len(cases), 3, figsize=(14, 3.2 * len(cases)), squeeze=False)
    for r, (name, focus) in enumerate(cases):
        rgb, disp = load(name)
        res, (x, y) = bokeh(rgb, disp, focus)
        for a, im in zip(axes[r], (rgb, depth_to_color(disp), res)):
            a.imshow(im)
            a.axis("off")
        axes[r, 0].plot(x, y, "o", ms=9, mfc="none", mec="red", mew=2)
    for a, t in zip(axes[0], ("Оролт (улаан тойрог нь фокус)", "Depth map", "Бүдгэрүүлсэн үр дүн")):
        a.set_title(t)
    fig.tight_layout()
    fig.savefig(out, dpi=100)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="DPT_Large")
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    args = ap.parse_args()
    out = args.results / "applications"
    out.mkdir(parents=True, exist_ok=True)

    def load(name):
        npy = args.results / "depth_npy" / f"{name}_{args.model}.npy"
        if not npy.exists():
            raise SystemExit(f"{npy} алга. Эхлээд: python -m src.run_inference")
        return read_image(ROOT / "data" / "images" / f"{name}.jpg"), np.load(npy).astype(np.float32)

    # keep: far-ын энэ хувиас холыг хасна (гэрийн зурагт хол газар гэрийг дарчихдаг)
    for name, far, keep in (("corridor", 10.0, 0.9), ("ger", 10.0, 0.35)):
        rgb, disp = load(name)
        plot_point_cloud(rgb, disp, out / f"pointcloud_{name}.png", name, far=far, keep=keep)
        pts, col = backproject(relative_to_depth(disp, far=far), rgb, step=2, max_depth=keep * far)
        save_ply(out / f"pointcloud_{name}.ply", pts, col)
        print(f"{name}: {len(pts)} цэг")

    plot_bokeh([("person", (0.50, 0.50)), ("ger", (0.62, 0.62)), ("fence", (0.17, 0.53))],
               load, out / "bokeh.png")
    print("Хадгалсан:", out)


if __name__ == "__main__":
    main()
