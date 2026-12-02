"""Бие даалтын Word тайланг results/ доторх үр дүнгээс үүсгэнэ.

    python scripts/build_report.py      # -> report/Bie_Daalt_Tailan.docx

Тоон утгуудыг CSV-ээс уншдаг тул үр дүнг дахин гаргасны дараа энэ скриптийг
ажиллуулахад тайлан шинэчлэгдэнэ. Гараар зассан бол дахин ажиллуулахад дарагдана.
"""
import csv
import io
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report" / "Bie_Daalt_Tailan.docx"
MODELS = ["DPT_Large", "DPT_Hybrid", "MiDaS_small"]


def read(name, key="model"):
    with open(RES / name, encoding="utf-8") as f:
        return {r[key]: r for r in csv.DictReader(f)} if key else list(csv.DictReader(f))


speed = read("speed_benchmark.csv")
nyu = read("nyu_metrics.csv")
per_image = read("nyu_per_image.csv", key=None)
BASE = "Тогтмол гүн"
S = {m: float(speed[m]["sec_per_image"]) for m in MODELS}
A = {m: float(nyu[m]["AbsRel"]) for m in [*MODELS, BASE]}
D = {m: float(nyu[m]["delta1"]) for m in [*MODELS, BASE]}
ERR = {m: 100 * (1 - D[m]) for m in D}
absrel = {}
for r in per_image:
    absrel.setdefault(r["image"], {})[r["model"]] = float(r["AbsRel"])
large_wins = sum(v["DPT_Large"] < v["DPT_Hybrid"] for v in absrel.values())
small_worst = sum(v["MiDaS_small"] > max(v["DPT_Large"], v["DPT_Hybrid"]) for v in absrel.values())
N = len(absrel)

# ------------------------------------------------------------------ нүүр
d = docx.Document(ROOT / "report" / "cover_template.docx")


def replace_text(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return
    assert old in p.text, (old, p.text)
    full = p.text.replace(old, new)
    p.runs[0].text = full
    for r in p.runs[1:]:
        r.text = ""


replace_text(d.paragraphs[3], "ЛАБОРАТОРИЙН АЖИЛ №7, 8", "БИЕ ДААЛТЫН АЖИЛ")
t0 = d.tables[0]
replace_text(t0.rows[0].cells[1].paragraphs[0], "Аяганы instance segmentation (YOLOv8-seg)",
             "MiDaS ашиглан нэг зурагнаас гүн тооцоолох (Monocular Depth Estimation)")
replace_text(t0.rows[2].cells[0].paragraphs[0], "Гүйцэтгэсэн оюутан:", "Гүйцэтгэсэн баг:")
cell = t0.rows[2].cells[1]
replace_text(cell.paragraphs[0], "Б.Төгөлдөр /B242270047/", "11-р баг")
for name in ("Б.Төгөлдөр /B242270047/", "С.Итгэл /B242270031/", "А.Базарсад /B242270065/"):
    q = cell.add_paragraph()
    q.paragraph_format.space_after = Pt(0)
    r = q.add_run(name)
    src = cell.paragraphs[0].runs[0]
    r.font.size, r.font.name, r.bold = src.font.size, src.font.name, src.bold
replace_text(d.tables[1].rows[0].cells[1].paragraphs[0], "2026 оны 11 дүгээр сарын 17",
             "2026 оны 12 дугаар сарын 02")
# Гурван нэр нэмсэн тул "Улаанбаатар хот" дараагийн хуудас руу шилжихгүйн тулд хоосон мөр хасна
blank = [q for q in d.paragraphs[5:16] if not q.text.strip()]
for q in blank[-4:]:
    q._element.getparent().remove(q._element)

# ------------------------------------------------------------ туслахууд
fig_no = tab_no = 0


def h(t):
    d.add_paragraph(t, style="Heading 2")


def p(t):
    d.add_paragraph(t).alignment = AL.JUSTIFY


def bullets(items):
    for t in items:
        q = d.add_paragraph(t, style="List Bullet")
        q.alignment = AL.JUSTIFY


def caption(t, keep_next=False):
    q = d.add_paragraph()
    q.alignment = AL.CENTER
    q.add_run(t).font.size = Pt(10)
    q.paragraph_format.keep_with_next = keep_next


def fig(src, cap, width=16.0):
    global fig_no
    fig_no += 1
    im = Image.open(src) if isinstance(src, (str, Path)) else src
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=88)
    buf.seek(0)
    q = d.add_paragraph()
    q.alignment = AL.CENTER
    q.paragraph_format.keep_with_next = True
    q.add_run().add_picture(buf, width=Cm(width))
    caption(f"Зураг {fig_no}. {cap}")


def table(rows, cap, widths):
    global tab_no
    tab_no += 1
    caption(f"Хүснэгт {tab_no}. {cap}", keep_next=True)
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", "808080")):
            e.set(qn(f"w:{k}"), v)
        b.append(e)
    t._tbl.tblPr.append(b)
    for i, row in enumerate(rows):
        t.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, txt in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths[j])
            q = c.paragraphs[0]
            q.alignment = AL.LEFT if j == 0 else AL.CENTER
            q.paragraph_format.space_before = q.paragraph_format.space_after = Pt(2)
            q.paragraph_format.keep_with_next = i < len(rows) - 1
            r = q.add_run(txt)
            r.font.size = Pt(10.5)
            r.bold = i == 0
    d.add_paragraph().paragraph_format.space_after = Pt(0)


def grid(names, title_row=True):
    """data/images + results/depth_maps-аас сонгосон зургуудын жижиг grid."""
    tiles = []
    for n in names:
        row = [Image.open(ROOT / "data" / "images" / f"{n}.jpg").convert("RGB")]
        row += [Image.open(RES / "depth_maps" / f"{n}_{m}.png").convert("RGB") for m in MODELS]
        tiles.append([im.resize((400, 260)) for im in row])
    pad = 8
    out = Image.new("RGB", (4 * 400 + 3 * pad, len(tiles) * 260 + (len(tiles) - 1) * pad), "white")
    for r, row in enumerate(tiles):
        for c, im in enumerate(row):
            out.paste(im, (c * (400 + pad), r * (260 + pad)))
    return out


# ------------------------------------------------------------------- бие
h("Оршил")
p("Энгийн нэг камераар авсан зурагт гүний мэдээлэл хадгалагддаггүй. Гэсэн хэдий ч хүн нэг нүдээ аниад ч аль зүйл ойр, "
  "аль нь хол байгааг ойролцоогоор хэлж чаддаг. Перспектив, биетийн ердийн хэмжээ, нэг биет нөгөөгөө халхлах байдал зэрэг "
  "шинж тэмдгийг ашигладаг. Монокуляр гүний тооцоолол (monocular depth estimation) нь ийм шинж тэмдгийг нейрон сүлжээнд "
  "сургаж, ганц зурагнаас гүний зураг (depth map) гаргах асуудал юм.")
p("Манай баг бие даалтын 20 сэдвийн жагсаалтаас №10 буюу MiDaS загварыг сонгосон. MiDaS нь Intel-ийн судлаачдын "
  "хөгжүүлсэн, олон өөр датасетыг хольж сургаснаараа сургалтад огт ороогүй орчинд ч сайн ажилладаг загвар юм. "
  "Ажлын код, үр дүн бүгд GitHub дээрх github.com/Tugu8/Computeriin-haraa репод байгаа.")

h("Зорилго ба зорилт")
p("Ажлын зорилго нь MiDaS загварын онолыг ойлгож, өөрсдийн орчинд ажиллуулаад, хэр нарийвчлалтай болон ямар үед алддагийг "
  "туршилтаар тогтоох явдал байлаа. Үүний тулд дараах зорилтуудыг тавьсан:")
bullets(["Өгүүллийн гол санаа болох олон датасет хольж сургах арга, scale-and-shift invariant loss, zero-shot transfer-ийг судлах.",
         "torch.hub-аар DPT_Large, DPT_Hybrid, MiDaS_small гэсэн гурван загварыг ачаалж, нийтлэг inference функц бичих.",
         "Гурван загварын хурд болон чанарыг ижил зургууд дээр харьцуулах.",
         "Бодит гүнтэй NYU Depth V2 датасет дээр AbsRel, δ<1.25 үзүүлэлтээр тоон үнэлгээ хийх.",
         "Загвар алддаг тохиолдлуудыг олж, шалтгааныг нь тайлбарлах.",
         "Depth map-ийн хэрэглээ болгож 3D point cloud болон арын фон бүдгэрүүлэх эффект хийх."])

h("1. Онолын судалгаа")
p("Камер 3D цэгийг зураг руу буулгахдаа X, Y координатыг гүн Z-д хуваадаг. Иймээс бүх цэгийг ижил тоогоор үржүүлэхэд "
  "зураг огт өөрчлөгдөхгүй. Ойрхон жижиг байшин, хол том байшин хоёр яг адилхан харагдаж болно. Тиймээс нэг зурагнаас "
  "метрээр хэмжсэн гүнийг зөвхөн геометрээр олох боломжгүй бөгөөд загвар өгөгдлөөс сурсан туршлагадаа тулгуурлана.")
p("MiDaS нь метрийн гүн биш, харьцангуй урвуу гүн (relative inverse depth) гаргадаг. Загварын гаралтыг p гэвэл бодит "
  "гүнтэй 1/Z ≈ s·p + t гэсэн хамааралтай. Энд s нь масштаб, t нь шилжилт бөгөөд зураг бүрт өөр, загвар тэдгээрийг "
  "мэддэггүй. Тиймээс гаралт нь аль цэг ойр, аль нь хол болохыг сайн харуулдаг ч \"хана 3 метрт байна\" гэж хэлж чадахгүй.")
p("Өгүүллийн гол санаа нь олон датасетыг хольж сургах явдал. Ганц датасет нь орчны олон янз байдлыг хамарч чаддаггүй. "
  "Жишээлбэл, NYU нь зөвхөн дотор өрөө, KITTI нь зөвхөн машины зам харуулдаг. Өгүүлэлд ReDWeb, DIML Indoor, 3D Movies, "
  "MegaDepth, WSVD гэсэн таван датасетыг хольсон. Эдгээрийн гүнийг өөр өөр аргаар буюу стерео зураг, RGB-D мэдрэгч, "
  "Structure from Motion-оор гаргасан тул масштаб, шилжилт нь хоорондоо таардаггүй. 3D киноны хувьд камерын параметр ч мэдэгдэхгүй.")
p("Энэ асуудлыг scale-and-shift invariant loss шийддэг. Loss тооцохын өмнө таамаглал болон бодит утгыг тус бүрийг нь "
  "медиан ба дундаж абсолют хазайлтаар нормчилдог. Ингэснээр масштаб, шилжилтийн зөрүү loss-д нөлөөлөхгүй. Мөн хамгийн их "
  "алдаатай 20% пикселийг хаяж, өгөгдөл дэх буруу утгаас хамгаалдаг. Ирмэгийг тод гаргахын тулд дөрвөн масштаб дээр "
  "градиент тааруулах нэмэлт гишүүн ашигладаг. Датасетуудыг хольж сургахдаа Pareto-optimal multi-task аргыг хэрэглэсэн.")
p("Загварын чадварыг шалгахдаа өгүүлэлд zero-shot cross-dataset transfer аргыг ашигласан. Энэ нь загварыг сургалтад огт "
  "ороогүй датасет дээр нэмж сургалгүй шалгах гэсэн үг. Бидний ашигласан DPT загварууд нь Vision Transformer encoder-тэй "
  "MiDaS v3 хувилбар бөгөөд MIX 6 гэж нэрлэсэн 1.4 сая орчим зурагтай холимог дээр сургагдсан. NYU энэ холимогт ороогүй тул "
  "бидний NYU дээрх туршилт бас zero-shot болно. Онолын дэлгэрэнгүй тайлбар, томьёонууд репогийн report/theory.md файлд бий.")
table([["Загвар", "Encoder", "Оролт", "Параметр"],
       ["DPT_Large", "ViT-L/16", "384", f"{float(speed['DPT_Large']['params_M']):.0f} сая"],
       ["DPT_Hybrid", "ResNet-50 + ViT-B", "384", f"{float(speed['DPT_Hybrid']['params_M']):.0f} сая"],
       ["MiDaS_small", "EfficientNet-Lite3", "256", f"{float(speed['MiDaS_small']['params_M']):.0f} сая"]],
      "Ашигласан гурван загвар", [3.5, 4.5, 2.0, 3.0])

h("2. Ажлын орчин ба өгөгдөл")
p("Бүх туршилтыг GPU-гүй, 8 GB санах ойтой зөөврийн компьютерийн CPU дээр Python 3.12, PyTorch 2.15-аар хийсэн. "
  "Загваруудыг torch.hub-аар intel-isl/MiDaS репоноос ачаалсан. DPT_Large-ийн жингийн файл дангаараа 1.4 GB тул санах ой "
  "хүрэлцэхгүй болохоос сэргийлж загваруудыг нэг нэгээр нь ачаалж, ажиллуулж дуусаад санах ойгоос чөлөөлсөн.")
p("Харьцуулалтад Wikimedia Commons-оос авсан 14 зураг ашигласан. Тэдгээрийн зургаа нь гадаа, дотор, хүн, Сүхбаатарын "
  "талбай зэрэг ердийн зураг, хоёр нь Монгол гэр болон номын сангийн зураг. Үлдсэн зургаа нь загварыг санаатайгаар хуурах "
  "толь, шилэн фасад, ус, ханын зураг, торон хашаа, мөчрийн зургууд. Зураг бүрийн эх хаяг, зохиогч, лицензийг "
  "data/sources.txt файлд бичсэн.")
p("Тоон үнэлгээнд NYU Depth V2 датасетын албан ёсны 654 test зургаас жигд алхмаар сонгосон 30 зургийг ашигласан. "
  "Датасет нь 2.8 GB хэмжээтэй нэг HDF5 файл байдаг. Харин сервер нь файлын хэсгийг тусад нь татах HTTP range хүсэлт дэмждэг "
  "тул h5py, fsspec сангаар зөвхөн хэрэгтэй 30 зургийн өгөгдлийг уншсан. Нэг зураг 10 секунд орчимд татагдсан.")

h("3. Загвар ба inference")
p("src/depth.py файлд бүх хэсэгт ашиглах нийтлэг функцуудыг бичсэн. load_model функц загвар болон түүнд тохирох "
  "transform-ыг ачаална. predict_depth функц зургийг загварын оролтын хэмжээ рүү харьцааг нь хадгалан багасгаж, ImageNet-ийн "
  "утгаар нормчилно. Дараа нь загвараар гүнийг таамаглаад, bicubic интерполяциар эх зургийн хэмжээ рүү буцааж томруулна. "
  "Ингэснээр depth map эх зурагтай пиксел бүрээрээ давхцана.")
p("Ажиллуулах явцад нэг асуудал гарсан. MiDaS_small загвар EfficientNet backbone-ийг өөр hub репоноос татдаг бөгөөд тэр "
  "репод итгэх эсэхийг input()-ээр асуудаг. Скрипт дотор энэ асуулт хариугүй үлдэж гацдаг байсан тул тэр репог урьдчилан "
  "trust_repo=True-гээр бүртгэж зассан.")
fig(grid(["person", "ulaanbaatar", "corridor", "ger", "library"]),
    "Ердийн зургууд дээрх гурван загварын үр дүн (зүүнээс: оролт, DPT_Large, DPT_Hybrid, MiDaS_small). "
    "Шар нь ойр, хар нь хол.")
p("Ердийн зургууд дээр гурван загвар бүгд үндсэн бүтцийг зөв гаргасан. Коридорын перспектив, замын налуу, хүнийг "
  "арын фоноос ялгах зэрэгт алдаа бараг гараагүй. Ялгаа нь нарийн хэсэгт харагдаж байна. DPT_Large, DPT_Hybrid хоёр "
  "цанын саваа, цахилгааны утас, гэрийн дээврийн яндан, номын сангийн цонхны хүрээг тод гаргасан бол MiDaS_small "
  "эдгээрийг бүдгэрүүлж, заримыг нь бүр алга болгосон.")

h("4. Хурдны харьцуулалт")
p(f"Загвар бүрийг нэг зураг дээр нэг удаа халаагаад, дараа нь таван удаа ажиллуулж дундаж хугацааг хэмжсэн. DPT_Large "
  f"нэг зурагт {S['DPT_Large']:.1f} секунд, DPT_Hybrid {S['DPT_Hybrid']:.1f} секунд, MiDaS_small {S['MiDaS_small']:.2f} "
  f"секунд зарцуулсан. Хамгийн жижиг загвар DPT_Large-аас {S['DPT_Large'] / S['MiDaS_small']:.0f} дахин хурдан, секундэд "
  f"{1 / S['MiDaS_small']:.0f} орчим кадр боловсруулж байгаа тул CPU дээр ч вэбкамерын бичлэгт ашиглаж болохоор байна.")
p("Хурдыг эхлээд 11 сарын 24-нд хэмжихэд DPT_Large 13.5 секунд гарч байсан. Компьютер дээр нээлттэй байсан Chrome, "
  "SQL Server зэрэг програмуудыг хааж санах ой суллаад дахин хэмжихэд хоёр дахин хурдан болсон. Гэхдээ хоёр хэмжилтэд "
  "ашигласан зураг өөр байсан тул ялгааны яг шалтгааныг тодорхой хэлэх боломжгүй. Ер нь CPU дээрх хугацаа тухайн үеийн "
  "ачааллаас их хамаардгийг анхаарах хэрэгтэй.")

h("5. NYU Depth V2 дээрх тоон үнэлгээ")
p("Зөвхөн нүдээр харж харьцуулах нь хангалтгүй тул Kinect мэдрэгчээр бодит гүнийг нь хэмжсэн NYU зургууд дээр загваруудыг "
  "тоогоор үнэлсэн. MiDaS-ийн гаралт масштаб, шилжилтгүй тул зураг бүрт s, t-г урвуу гүн дээр хамгийн бага квадратын "
  "аргаар олж тааруулсан. Дараа нь метр рүү хөрвүүлж, зөвхөн мэдрэгч бодитоор хэмжсэн, 10 метрээс ойр пикселүүд дээр "
  "үзүүлэлтээ тооцсон. Зургийн захад мэдрэгчийн өгөгдөл муу байдаг тул түгээмэл хэрэглэгддэг Eigen crop-оор захыг хассан.")
p("Тааруулах алхам буруу бичигдвэл бүх тоо буруу гарах тул эхлээд хиймэл өгөгдөл дээр шалгасан. s, t нь мэдэгдэж байгаа "
  "өгөгдөл өгөхөд код тэдгээрийг яг буцааж олсон бөгөөд шуугиантай өгөгдөл дээр numpy-ийн polyfit-тэй ижил үр дүн гаргасан. "
  "Мөн загварын үр дүнг ямар нэг суурьтай харьцуулахын тулд зураг бүрт хамгийн сайн тохирох ганц тогтмол гүнийг "
  "\"тогтмол гүн\" суурь болгон авсан.")
rows = [["Загвар", "AbsRel ↓", "RMSE, м ↓", "δ<1.25 ↑", "δ>1.25, % (өгүүлэл)"]]
paper = {"DPT_Large": "8.32", "DPT_Hybrid": "8.69", "MiDaS_small": "-", BASE: "-"}
for m in [BASE, *MODELS]:
    rows.append([m, f"{A[m]:.3f}", f"{float(nyu[m]['RMSE']):.3f}", f"{D[m]:.3f}", f"{ERR[m]:.1f} ({paper[m]})"])
table(rows, f"NYU Depth V2-ийн {N} test зураг дээрх дундаж үзүүлэлт", [3.4, 2.4, 2.4, 2.4, 4.2])
p(f"Гурван загвар бүгд тогтмол гүнээс хамаагүй сайн гарсан. Тогтмол гүний AbsRel {A[BASE]:.2f} байхад загваруудынх "
  f"{A['DPT_Large']:.3f}-{A['MiDaS_small']:.3f} байна. Өгүүлэлд NYU дээрх δ>1.25 алдааг DPT_Large-д 8.32%, DPT_Hybrid-д "
  f"8.69% гэж өгсөн. Манай {N} зургийн дээж дээр {ERR['DPT_Large']:.1f}% ба {ERR['DPT_Hybrid']:.1f}% гарсан. Дээж жижиг "
  f"тул яг ижил гарахгүй нь ойлгомжтой. Гэхдээ ойролцоо гарсан нь бидний үнэлгээ зөв хийгдсэнийг харуулж байна.")
p(f"Дунджаар DPT_Large хамгийн сайн гарсан ч DPT_Hybrid-ээс ялгаа нь бага. Зураг бүрээр харахад {N} зургийн {large_wins}-д "
  f"нь л DPT_Large илүү байсан. Тиймээс энэ дээжээр DPT_Large илт давуу гэж дүгнэх боломжгүй. Харин MiDaS_small "
  f"{N} зургийн {small_worst}-д нь хамгийн муу гарсан бөгөөд жижиг загварын сул тал тогтвортой ажиглагдсан.")
fig(RES / "nyu_examples.png", "Хамгийн сайн, дундаж, хамгийн муу NYU зургууд. Бодит гүн дээрх цагаан хэсэг нь мэдрэгч "
    "хэмжээгүй пиксел, алдааны зурагт улаан нь их алдаа.")
p("Хамгийн сайн үр дүн хавтгай хана, самбартай энгийн зураг дээр гарсан. Хамгийн муу нь олон цүнх, тавиуртай дэлгүүрийн "
  "зураг байв. Алдааны зургаас харахад алдаа биетийн ирмэг болон хол байгаа тавиурууд дээр төвлөрч байна. Загвар тавиурын "
  "гүнийг бодит байдлаас ойр гэж таасан нь харагдаж байна.")

h("6. Загвар алдах тохиолдлууд")
p("Загвар гүнийг зургийн шинж тэмдгээс таадаг тул эдгээр шинж тэмдэг хуурамч байвал алдах ёстой гэж бодсон. Үүнийг шалгахын "
  "тулд зориуд хэцүү зургаа сонгосон.")
fig(RES / "failure_cases.png", "Хэцүү зургууд дээрх үр дүн (толь, шилэн фасад, ус, ханын зураг, торон хашаа, мөчир)", 14.5)
bullets([
    "Толь: Толинд туссан өрөөг гурван загвар бүгд ханан цаана үргэлжилсэн гүн орон зай гэж ойлгосон. Бодит байдал дээр толь нь хавтгай гадаргуу.",
    "Шилэн фасад: Шилэнд тэнгэр туссан тул DPT_Large хэдэн шилийг хол тэнгэр мэт харанхуйгаар будаж, хавтгай ханыг цоорхойтой мэт болгосон. Нөгөө хоёр загвар ерөнхий налуу л гаргасан.",
    "Ус: Уснаас ойсон овоохой, ууланд загварууд жинхэнэ биет шиг ойрын гүн өгсөн.",
    "Ханын зураг: Хананд зурсан бүрээг гурван загвар бүгд хананаас цухуйсан биет гэж харсан. Зураач хүнийг хуурахын тулд ашигласан перспектив, сүүдэрт загвар ч мөн хууртсан.",
    "Торон хашаа, мөчир: Энд эсрэгээрээ DPT загварууд маш сайн ажилласан. Нарийн утас, мөчир бүрийг ялгаж чадсан. Харин MiDaS_small лемурын нүүр, хашаа хоёрыг нэг толбо болгосон нь 256 пикселийн жижиг оролт, CNN encoder-ийн хязгаарыг харуулж байна."])
p("Эдгээр туршилтаас харахад загвар \"юу харагдаж байна\" гэдгийг сайн мэдэх ч \"энэ ойлт уу, бодит биет үү\" гэдгийг "
  "ялгаж чаддаггүй. Иймээс толь, шилтэй орчинд ажиллах робот зэрэгт MiDaS-ийн гаралтыг дангаар нь итгэж болохгүй.")

h("7. Дүрслэл ба хэрэглээ")
p("Depth map-ийг харуулахдаа inferno, magma, gray гэсэн гурван colormap-ийг харьцуулсан. inferno, magma нь гэрэлтэлт нь "
  "жигд өөрчлөгддөг colormap тул ойр, холын ялгаа тод харагддаг. gray дээр жижиг ялгаанууд бараг харагдахгүй байсан тул "
  "бусад бүх зурагт inferno-г ашигласан.")
fig(RES / "colormaps.png", "Ижил depth map-ийг гурван өөр colormap-аар харуулсан нь", 14.5)
fig(RES / "model_comparison.png", "Гурван загварын хурд болон NYU дээрх нарийвчлал")
p("Хэрэглээний эхнийх нь depth map-аас 3D point cloud үүсгэх байлаа. Пиксел бүрийг pinhole камерын загвараар буцааж 3D "
  "цэг болгосон. MiDaS-ийн гаралт масштабгүй тул урвуу гүнийг 1-10 нэгжийн муж руу шилжүүлж, камерын харах өнцгийг 60 градус "
  "гэж таамагласан. Эхний оролдлогоор гэрийн зураг дээр тэнгэр нь гэрийн ард босоо хана шиг гарсан. Шалтгааныг нь шалгахад "
  "зургийн захын цөөн хэдэн пикселийн хэт бага утгаас болж тэнгэр хамгийн хол цэг болж чадаагүй байв. Хамгийн бага утгын "
  "оронд 2 дахь перцентилийг авснаар тэнгэр зөв хасагдсан.")
fig(RES / "applications" / "pointcloud_ger.png", "Гэрийн зургаас үүсгэсэн 3D point cloud")
p("Дээрээс харахад гэрийн муруй хана тод харагдаж байна. Гэхдээ гэрийн ирмэг дээр ойрын болон холын гадаргууг холбосон "
  "\"нисдэг\" цэгүүд гарсан. Depth map ирмэг дээрээ огцом биш, гөлгөр шилжилттэй байдагтай холбоотой. Үр дүнг .ply файлаар "
  "хадгалсан тул MeshLab, CloudCompare зэрэг програмаар эргүүлж харж болно.")
p("Хоёр дахь хэрэглээ нь утасны portrait горимтой төстэй арын фон бүдгэрүүлэх эффект. Хэрэглэгчийн сонгосон фокусын цэгийн "
  "гүнийг авч, пиксел бүрийн гүн түүнээс хэр зөрж байгаагаар бүдгэрлийн хэмжээг тогтоосон. Энгийн Gaussian blur хэрэглэхэд "
  "тод хүний өнгө арын фон руу нэвчиж, хүний эргэн тойронд гэрэлтсэн хүрээ үүсдэг. Үүнээс сэргийлж бүдгэрэх пикселүүдийн "
  "жинтэй blur ашигласан.")
fig(RES / "applications" / "bokeh.png", "Гүнд суурилсан арын фон бүдгэрүүлэлт. Улаан тойрог нь фокусын цэг.", 14.5)
p("Хүн, гэрийн зураг дээр үр дүн нэлээд бодитой гарсан бөгөөд цанын нарийн саваа хүртэл тод үлдсэн. Хашааны зураг дээр "
  "лемурын нүдийг фокус болгоход хашаа лемуртай ойролцоо гүнд байгаа тул тод хэвээр үлдсэн. Хоёр биет ойрхон байвал "
  "гүнээр нь салгахад хэцүү гэдгийг энэ харуулж байна.")

h("Дүгнэлт")
p(f"Энэ ажлаар MiDaS-ийн гурван загварыг ажиллуулж, хурд, нарийвчлал, алдааны тохиолдлыг нь судаллаа. Бодит гүнтэй NYU "
  f"зургууд дээр DPT_Large {ERR['DPT_Large']:.1f}%, DPT_Hybrid {ERR['DPT_Hybrid']:.1f}%, MiDaS_small {ERR['MiDaS_small']:.1f}% "
  f"алдаатай пиксел гаргасан бөгөөд DPT загваруудын үр дүн өгүүлэлд мэдээлсэн үр дүнтэй ойролцоо гарсан. Хоёр DPT загварын "
  f"ялгаа бага байсан ч DPT_Hybrid нь бараг хоёр дахин хурдан. Тиймээс чанар чухал үед DPT_Hybrid, бодит хугацаанд ажиллах "
  f"шаардлагатай үед MiDaS_small-ийг сонгох нь зөв гэж дүгнэсэн.")
p("Хамгийн сонирхолтой нь алдааны тохиолдлууд байлаа. Загварууд толь, ус, шилэн дээрх ойлтыг болон хананд зурсан 3D зургийг "
  "жинхэнэ биет гэж ойлгосон. Ганц зурагнаас гүн тооцоолох нь зөвхөн туршлагад тулгуурласан таамаглал гэдгийг эдгээр "
  "тохиолдол сайн харуулж байна. Мөн MiDaS-ийн гаралт харьцангуй тул 3D сэргээлт, хэмжилт хийхэд нэмэлт мэдээлэл хэрэгтэй.")
p("Цаашид өөрсдийн утсаар авсан зураг дээр туршиж, лазер хэмжигчээр хэмжсэн зайтай харьцуулах, мөн метрийн гүн шууд "
  "гаргадаг ZoeDepth, Depth Anything зэрэг шинэ загваруудтай харьцуулах боломжтой.")

h("Ашигласан материал")
for ref in [
    "R. Ranftl, K. Lasinger, D. Hafner, K. Schindler, V. Koltun. Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-shot Cross-dataset Transfer. IEEE TPAMI, 2022. arXiv:1907.01341",
    "R. Ranftl, A. Bochkovskiy, V. Koltun. Vision Transformers for Dense Prediction. ICCV, 2021. arXiv:2103.13413",
    "N. Silberman, D. Hoiem, P. Kohli, R. Fergus. Indoor Segmentation and Support Inference from RGBD Images. ECCV, 2012 (NYU Depth V2).",
    "D. Eigen, C. Puhrsch, R. Fergus. Depth Map Prediction from a Single Image using a Multi-Scale Deep Network. NeurIPS, 2014.",
    "isl-org/MiDaS, GitHub репо: https://github.com/isl-org/MiDaS",
    "Туршилтын зургууд: Wikimedia Commons (зохиогч, лицензийг data/sources.txt-д жагсаасан).",
]:
    d.add_paragraph(ref, style="List Number").alignment = AL.LEFT

h("Хавсралт. Репогийн бүтэц")
table([["Файл", "Агуулга"],
       ["src/depth.py", "Загвар ачаалах, depth map гаргах, хурд хэмжих"],
       ["src/run_inference.py", "14 зураг × 3 загвар, хурдны хэмжилт"],
       ["src/fetch_nyu.py", "NYU-ийн test зургуудыг хэсэгчлэн татах"],
       ["src/evaluate.py", "Scale/shift тааруулалт, AbsRel, RMSE, δ<1.25"],
       ["src/visualize.py", "Colormap, алдааны тохиолдол, нэгдсэн хүснэгт"],
       ["src/applications.py", "3D point cloud (.ply), bokeh"],
       ["notebooks/main.ipynb", "Бүх хэсгийг дарааллаар нь ажиллуулсан notebook"],
       ["report/theory.md", "Онолын дэлгэрэнгүй тайлбар, томьёо"]],
      "Репогийн гол файлууд (github.com/Tugu8/Computeriin-haraa)", [5.0, 9.0])

d.save(OUT)
print("saved", OUT.name, fig_no, "figures,", tab_no, "tables,", round(OUT.stat().st_size / 1e6, 1), "MB")
