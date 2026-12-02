"""NYU Depth V2-ийн албан ёсны test хэсгээс цөөн зураг татна.

Labeled датасет нь нэг том (2.8 GB) HDF5 (.mat) файл. Сервер нь HTTP range
хүсэлт дэмждэг тул h5py-аар зөвхөн хэрэгтэй хэсгийг нь уншина.

    python -m src.fetch_nyu --n 30      # data/nyu/ руу хадгална

Датасетийг судалгааны зорилгоор түгээдэг тул data/nyu/-г репо руу оруулаагүй.
"""
import argparse
import io
import urllib.request
from pathlib import Path

import fsspec
import h5py
import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://horatio.cs.nyu.edu/mit/silberman/"


def select_indices(n):
    """654 test зургаас жигд алхмаар n ширхгийг сонгоно (0-ээс эхэлсэн индекс)."""
    with urllib.request.urlopen(BASE + "indoor_seg_sup/splits.mat") as r:
        test = loadmat(io.BytesIO(r.read()))["testNdxs"].ravel().astype(int) - 1
    return test[np.linspace(0, len(test) - 1, n).round().astype(int)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "nyu")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    url = BASE + "nyu_depth_v2/nyu_depth_v2_labeled.mat"
    with fsspec.open(url, block_size=2**18, cache_type="readahead") as f, h5py.File(f, "r") as h5:
        for i in select_indices(args.n):
            path = args.out / f"nyu_{i:04d}.npz"
            if path.exists():
                continue
            # MATLAB-ийн багана түрүүлсэн дараалал: (3, W, H) -> (H, W, 3), (W, H) -> (H, W)
            rgb = h5["images"][i].transpose(2, 1, 0)
            depth = h5["depths"][i].T      # нүхийг нь бөглөсөн гүн (метр)
            raw = h5["rawDepths"][i].T     # мэдрэгчийн түүхий гүн, 0 = хэмжилтгүй
            tmp = path.with_suffix(".tmp")
            with open(tmp, "wb") as out:
                np.savez_compressed(out, rgb=rgb, depth=depth, raw=raw)
            tmp.replace(path)
            print(path.name, rgb.shape, f"{depth.min():.2f}-{depth.max():.2f} м", flush=True)


if __name__ == "__main__":
    main()
