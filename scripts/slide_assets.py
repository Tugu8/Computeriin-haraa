"""Слайдад зориулсан нийлмэл зургуудыг report/slides_assets/ руу үүсгэнэ.

    python scripts/slide_assets.py
"""
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report" / "slides_assets"
MODELS = ["DPT_Large", "DPT_Hybrid", "MiDaS_small"]


def tile(path, size):
    return ImageOps.fit(Image.open(path).convert("RGB"), size, Image.LANCZOS)


def rows(names, cols_fn, size=(420, 270), pad=10):
    grid = [[tile(p, size) for p in cols_fn(n)] for n in names]
    w = len(grid[0]) * size[0] + (len(grid[0]) - 1) * pad
    h = len(grid) * size[1] + (len(grid) - 1) * pad
    out = Image.new("RGB", (w, h), "white")
    for r, row in enumerate(grid):
        for c, im in enumerate(row):
            out.paste(im, (c * (size[0] + pad), r * (size[1] + pad)))
    return out


def img(n):
    return ROOT / "data" / "images" / f"{n}.jpg"


def dm(n, m):
    return RES / "depth_maps" / f"{n}_{m}.png"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows(["person", "library", "fence"], lambda n: [img(n)] + [dm(n, m) for m in MODELS]).save(
        OUT / "quality.jpg", quality=88)
    pairs = ["mirror", "glass_facade", "water", "mural"]
    rows(pairs, lambda n: [img(n), dm(n, "DPT_Large")], size=(460, 300)).save(OUT / "failures.jpg", quality=88)
    rows(["person"], lambda n: [img(n), dm(n, "DPT_Large")], size=(640, 430)).save(OUT / "title.jpg", quality=88)
    rows(["corridor"], lambda n: [img(n), dm(n, "DPT_Hybrid")], size=(640, 400)).save(OUT / "problem.jpg", quality=88)
    Image.open(RES / "nyu_examples.png").convert("RGB").save(OUT / "nyu_examples.jpg", quality=88)
    for n in ("pointcloud_ger", "bokeh"):
        Image.open(RES / "applications" / f"{n}.png").convert("RGB").save(OUT / f"{n}.jpg", quality=88)
    for p in sorted(OUT.iterdir()):
        print(p.name, Image.open(p).size)


if __name__ == "__main__":
    main()
