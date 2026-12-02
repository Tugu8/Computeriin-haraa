# Monocular Depth Estimation with MiDaS

CS322 Компьютерийн хараа, бие даалтын ажил, **11-р баг**, сэдэв №10.

Нэг энгийн (монокуляр) зурагнаас гүний зураг (depth map) гаргах MiDaS загварыг судалж, ажиллуулж, үр дүнг харьцуулан шинжилсэн.

- **Өгүүлэл:** [Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-shot Cross-dataset Transfer](https://arxiv.org/abs/1907.01341)
- **Код:** [isl-org/MiDaS](https://github.com/isl-org/MiDaS)

## Багийн гишүүд

| Код | Нэр |
|---|---|
| B242270047 | Б.Төгөлдөр |
| B242270031 | С.Итгэл |
| B242270065 | А.Базарсад |

## Ажлын хуваарь

Ажлыг эхэндээ гурван хэсэгт хувааж, хэсэг бүрийг нэг гишүүнд оноосон. Гишүүд хуваарьт хугацаандаа өөрийн хэсгийг гүйцэтгэж амжаагүй тул бүх хэсгийг Б.Төгөлдөр гүйцэтгэсэн.

| Хэсэг | Анх хариуцсан | Гүйцэтгэсэн |
|---|---|---|
| Загвар ба inference | Б.Төгөлдөр | Б.Төгөлдөр |
| Онол ба үнэлгээ | С.Итгэл | Б.Төгөлдөр |
| Дүрслэл ба хэрэглээ | А.Базарсад | Б.Төгөлдөр |

### Загвар ба inference

- [x] Colab/локал орчин бэлдэх (`torch`, `timm`, `opencv-python`), `requirements.txt` бичих
- [x] `torch.hub`-аар MiDaS загваруудыг ачаалах: `DPT_Large`, `DPT_Hybrid`, `MiDaS_small`
- [x] Зураг оруулаад depth map гаргадаг нийтлэг функц бичих (`src/depth.py`: transform → inference → эх хэмжээ рүү interpolate)
- [x] Гурван загварын хурдыг (нэг зурагт зарцуулах хугацаа, CPU) хэмжих: `results/speed_benchmark.csv`
- [x] Үндсэн notebook (`notebooks/main.ipynb`), бүх хэсгийг нэгтгэсэн
- [x] Репо, branch, merge

### Онол ба үнэлгээ

- [x] Өгүүллийн гол санааг товчлох: олон датасет хольж сургах, scale-and-shift invariant loss, zero-shot transfer (`report/theory.md`)
- [x] Монокуляр гүн тооцооллын асуудал, relative ба absolute depth-ийн ялгааг тайлбарлах (`report/theory.md`)
- [x] Туршилтын зургууд: гадаа, дотор, хүн, Монгол гэр, алдааны тохиолдол (нийт 14), эх сурвалж `data/sources.txt`
- [x] NYU Depth V2-ийн 30 test зураг дээр scale/shift тааруулаад AbsRel, RMSE, δ<1.25 тооцох (`src/fetch_nyu.py`, `src/evaluate.py`)
- [x] Загвар алдаа гаргасан тохиолдлуудыг (толь, шил, ус, ханын зураг, нарийн биет) олж тайлбарлах

### Дүрслэл ба хэрэглээ

- [x] Depth map-ийг inferno, magma, gray colormap-аар эх зурагтай зэрэгцүүлэх (`results/colormaps.png`)
- [x] Гурван загварын үр дүнг нэг хүснэгт, зурагт харьцуулах (`results/model_comparison.csv`, `.png`)
- [x] Depth map-аас 3D point cloud үүсгэх (matplotlib 3D + `.ply` файл, `src/applications.py`)
- [x] Гүнд суурилсан арын фон бүдгэрүүлэх (bokeh) эффект
- [x] Тайлан: `report/Bie_Daalt_Tailan.docx`

### Хамтдаа

- [x] Эцсийн үр дүнг шалгаж, дүгнэлт гаргах
- [x] Илтгэлийн слайд: `report/MiDaS_Iltgel.pptx` (11 слайд, тэмдэглэлтэй)

## Үр дүн

### NYU Depth V2 (30 test зураг, zero-shot)

Зураг бүрт inverse depth дээр масштаб, шилжилтийг хамгийн бага квадратын аргаар тааруулсны дараа хэмжсэн. "Тогтмол гүн" нь зураг бүрт хамгийн сайн тохирох ганц тоо буюу харьцуулах суурь.

| Загвар | AbsRel ↓ | RMSE, м ↓ | δ<1.25 ↑ | δ>1.25, % | Өгүүлэлд, % |
|---|---|---|---|---|---|
| Тогтмол гүн | 0.281 | 0.972 | 0.476 | 52.4 | |
| DPT_Large | **0.087** | 0.370 | **0.927** | **7.3** | 8.32 |
| DPT_Hybrid | 0.092 | **0.369** | 0.907 | 9.3 | 8.69 |
| MiDaS_small | 0.114 | 0.458 | 0.868 | 13.2 | |

DPT_Large, DPT_Hybrid хоёрын ялгаа бага. 30 зургийн 15-д нь л DPT_Large илүү гарсан.

![NYU жишээ](results/nyu_examples.png)

### Хурд (CPU, Intel, 8 GB RAM)

| Загвар | Параметр | Хугацаа / зураг |
|---|---|---|
| DPT_Large | 344 сая | ~7–13 с |
| DPT_Hybrid | 123 сая | ~4–5 с |
| MiDaS_small | 21 сая | ~0.2 с |

CPU дээрх хугацаа компьютерийн тухайн үеийн ачааллаас хамаарч өөр гардаг. Сүүлийн хэмжилт `results/speed_benchmark.csv`-д байгаа.

### Алдааны тохиолдлууд

Толь, шил, усны ойлтыг загварууд жинхэнэ орон зай гэж ойлгож, хананд зурсан 3D зургийг цухуйсан биет гэж харсан.

![Алдааны тохиолдлууд](results/failure_cases.png)

### Хэрэглээ

![Bokeh](results/applications/bokeh.png)

![Point cloud](results/applications/pointcloud_ger.png)

14 зураг × 3 загварын бүтэн харьцуулалт: [`results/comparison_grid.png`](results/comparison_grid.png).

## Ажиллуулах

**Colab:** `notebooks/main.ipynb`-г Colab-д нээгээд (File → Open notebook → GitHub → `Tugu8/Computeriin-haraa`) дарааллаар нь ажиллуулна. Runtime → GPU сонгосон бол илүү хурдан ажиллана.

**Локал:**
```bash
pip install -r requirements.txt
python -m src.run_inference      # data/images доторх 14 зураг × 3 загвар → results/
python -m src.fetch_nyu --n 30   # NYU Depth V2-ийн 30 test зураг → data/nyu/ (репод ороогүй)
python -m src.evaluate           # NYU дээрх үнэлгээ → results/nyu_*.csv, nyu_examples.png
python -m src.visualize          # colormap, алдааны тохиолдол, нэгдсэн хүснэгт
python -m src.applications       # 3D point cloud, bokeh → results/applications/
```

Тайлан, слайдыг дахин үүсгэх:
```bash
python scripts/build_report.py   # → report/Bie_Daalt_Tailan.docx
python scripts/slide_assets.py
npm install pptxgenjs && node scripts/build_slides.js   # → report/MiDaS_Iltgel.pptx
```

Кодоо ашиглах жишээ:
```python
from src.depth import load_model, predict_depth, read_image, depth_to_color
model, transform, device = load_model("DPT_Hybrid")   # эсвэл DPT_Large, MiDaS_small
depth = predict_depth(model, transform, read_image("data/images/road.jpg"), device)
# depth: эх зурагтай ижил H x W хэмжээтэй float32, утга том = ойрхон (relative inverse depth)
```

## Фолдерын бүтэц

```
notebooks/   main.ipynb, бүх хэсгийг гүйцэтгэсэн notebook
src/         depth.py, run_inference.py, fetch_nyu.py, evaluate.py, visualize.py, applications.py
scripts/     тайлан, слайд үүсгэх скриптүүд
data/images/ 14 туршилтын зураг (эх сурвалж, лиценз: data/sources.txt)
results/     depth map, хурд, NYU үнэлгээ, дүрслэл, хэрэглээ
report/      theory.md, Word тайлан, илтгэлийн слайд
```

## Ажиллах дүрэм

1. Гишүүн бүр өөрийн нэрээр branch үүсгэнэ: `git checkout -b <нэр>`.
2. Ажлаа commit хийгээд push хийж, `main` руу merge хийнэ.
3. Том файл (загварын жин `.pt`, `.pth`, NYU өгөгдөл) репо руу оруулахгүй. `torch.hub` болон `src/fetch_nyu.py` автоматаар татна.
