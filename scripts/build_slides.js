// Илтгэлийн слайд үүсгэнэ: report/MiDaS_Iltgel.pptx
//   python scripts/slide_assets.py
//   npm install pptxgenjs            (нэг удаа)
//   node scripts/build_slides.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const A = (f) => path.join(ROOT, "report", "slides_assets", f);
const OUT = path.join(ROOT, "report", "MiDaS_Iltgel.pptx");

function csv(file) {
  const [head, ...rows] = fs.readFileSync(path.join(ROOT, "results", file), "utf8").trim().split(/\r?\n/);
  const keys = head.split(",");
  return Object.fromEntries(rows.map((r) => {
    const v = r.split(",");
    return [v[0], Object.fromEntries(keys.map((k, i) => [k, v[i]]))];
  }));
}
const speed = csv("speed_benchmark.csv");
const nyu = csv("nyu_metrics.csv");
const MODELS = ["DPT_Large", "DPT_Hybrid", "MiDaS_small"];
const BASE = "Тогтмол гүн";
const err = (m) => (100 * (1 - Number(nyu[m].delta1))).toFixed(1);
const sec = (m) => Number(speed[m].sec_per_image);

const THEME = {
  name: "Inferno",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1E1A2E", lt1: "FFFFFF", dk2: "140B2E", lt2: "F4F1F8",
    accent1: "F98E09", accent2: "BC3754", accent3: "57106E", accent4: "FCD34D",
    accent5: "6B7280", accent6: "2F9E44", hlink: "BC3754", folHlink: "57106E",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Monocular Depth Estimation with MiDaS";
pres.author = "CS322, 11-р баг";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.9, w: 8.8, h: 1.2,
      fontSize: 38, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.15, w: 8.8, h: 0.6,
      fontSize: 18, color: C.accent1, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.7,
      fontSize: 28, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.2, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: "6B7280", align: "right" },
});

const notesOf = {};
let sectionTitle = "";
function slide(master, title, notes) {
  const s = pres.addSlide({ masterName: master, sectionTitle });
  if (title) s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
function section(t) { sectionTitle = t; pres.addSection({ title: t }); }
function text(s, t, o) { s.addText(t, { isTextBox: true, margin: 0, fontSize: 15, color: C.text1, valign: "top", ...o }); }
function bulletsOf(items, o = {}) {
  return items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 8, ...o } }));
}
function circle(s, x, y, label, name) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color: C.accent2 }, line: { type: "none" }, objectName: name });
  s.addText(label, { isTextBox: true, x, y, w: 0.5, h: 0.5, margin: 0, align: "center", valign: "middle",
    fontSize: 16, bold: true, color: C.background1, objectName: name + " label" });
}

// 1 ---------------------------------------------------------------- гарчиг
section("Танилцуулга");
let s = slide("TITLE_DARK", "Нэг зурагнаас гүн тооцоолох",
  "Сайн байна уу. Бид 11-р баг. Бие даалтын сэдэв маань MiDaS загвараар ганц энгийн зурагнаас гүний зураг гаргах. Баруун талын зурагт оролт болон загварын гаргасан depth map байна: шар нь ойр, хар нь хол.");
s.addText("MiDaS ашигласан монокуляр гүний тооцоолол", { placeholder: "body" });
s.addImage({ path: A("title.jpg"), x: 0.6, y: 3.0, w: 5.0, h: 1.667, objectName: "Hero image" });
text(s, [
  { text: "CS322 Компьютерийн хараа", options: { bold: true, breakLine: true } },
  { text: "11-р баг, сэдэв №10", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Б.Төгөлдөр  B242270047", options: { breakLine: true } },
  { text: "С.Итгэл  B242270031", options: { breakLine: true } },
  { text: "А.Базарсад  B242270065" },
], { x: 6.0, y: 3.0, w: 3.4, h: 1.7, fontSize: 14, color: C.background1, objectName: "Team" });

// 2 ---------------------------------------------------------------- асуудал
s = slide("CONTENT", "Асуудал: зураг гүнээ хадгалдаггүй",
  "Камер 3D цэгийг зураг руу буулгахдаа X, Y-г гүн Z-д хуваадаг. Тиймээс бүх цэгийг ижил тоогоор үржүүлэхэд зураг өөрчлөгдөхгүй. Нэг зурагнаас метрийн гүнийг геометрээр дангаар олох боломжгүй, загвар перспектив, хэмжээ, халхлалт зэрэг шинж тэмдгээс таана. MiDaS харьцангуй урвуу гүн гаргадаг, s ба t нь мэдэгдэхгүй.");
text(s, bulletsOf([
  "Ойрхон жижиг биет, хол том биет хоёр яг ижил зураг үүсгэж болно",
  "Загвар перспектив, биетийн хэмжээ, халхлалт зэрэг шинж тэмдгээс гүнийг таана",
  "MiDaS метр биш, харьцангуй урвуу гүн гаргана",
]), { x: 0.5, y: 1.3, w: 4.2, h: 2.4, objectName: "Problem bullets" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 3.95, w: 4.2, h: 0.9, rectRadius: 0.08,
  fill: { color: C.background2 }, line: { type: "none" }, objectName: "Formula card" });
text(s, [
  { text: "1 / Z  ≈  s · p + t", options: { fontFace: "Cambria", fontSize: 22, bold: true, color: C.accent3, breakLine: true } },
  { text: "s, t нь зураг бүрт өөр бөгөөд загвар тэдгээрийг мэддэггүй", options: { fontSize: 12, color: "6B7280" } },
], { x: 0.7, y: 4.03, w: 3.9, h: 0.75, valign: "middle", objectName: "Formula" });
s.addImage({ path: A("problem.jpg"), x: 5.0, y: 1.9, w: 4.5, h: 1.395, objectName: "Corridor pair" });
text(s, "Коридорын зураг ба DPT_Hybrid-ийн depth map. Шар нь ойр, хар нь хол.",
  { x: 5.0, y: 3.4, w: 4.5, h: 0.4, fontSize: 11, color: "6B7280", objectName: "Corridor caption" });

// 3 ---------------------------------------------------------------- онол
section("Онол");
s = slide("CONTENT", "MiDaS-ийн гурван гол санаа",
  "Нэгдүгээрт, ганц датасет олон янзын орчинг хамардаггүй тул стерео, RGB-D, SfM, 3D киноноос гаргасан таван датасетыг хольсон. Хоёрдугаарт, эдгээрийн масштаб, шилжилт таарахгүй тул loss тооцохоос өмнө медиан, дундаж хазайлтаар нормчилж, хамгийн их алдаатай 20%-ийг хаядаг. Гуравдугаарт, сургалтад ороогүй датасет дээр нэмж сургалгүй шалгадаг. Бид ч NYU дээр ингэж шалгасан.");
const ideas = [
  ["Олон датасет холих", "Стерео, RGB-D, SfM, 3D кино гэх мэт өөр эх сурвалжтай датасетуудыг хамт сургана. DPT загварууд 1.4 сая зурагтай MIX 6 холимог дээр сургагдсан."],
  ["Scale-shift invariant loss", "Loss тооцохоос өмнө таамаглал, бодит утгыг медиан болон дундаж хазайлтаар нормчилно. Хамгийн их алдаатай 20% пикселийг хаяна."],
  ["Zero-shot шалгалт", "Сургалтад огт ороогүй датасет дээр нэмж сургалгүй шалгана. Бид NYU Depth V2 дээр ингэж шалгасан."],
];
ideas.forEach(([h, b], i) => {
  const x = 0.5 + i * 3.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.35, w: 2.8, h: 3.5, rectRadius: 0.1,
    fill: { color: C.background2 }, line: { type: "none" }, objectName: `Idea ${i + 1} card` });
  circle(s, x + 0.25, 1.6, String(i + 1), `Idea ${i + 1} number`);
  text(s, h, { x: x + 0.25, y: 2.25, w: 2.3, h: 0.6, fontSize: 17, bold: true, color: C.text2, objectName: `Idea ${i + 1} head` });
  text(s, b, { x: x + 0.25, y: 2.9, w: 2.3, h: 1.8, fontSize: 13, objectName: `Idea ${i + 1} body` });
});

// 4 ---------------------------------------------------------------- загварууд
section("Туршилт");
s = slide("CONTENT", "Гурван загвар: хэмжээ ба хурд",
  `Гурван загварыг torch.hub-аар ачаалсан. GPU-гүй, 8 GB санах ойтой компьютерийн CPU дээр хэмжсэн. MiDaS_small DPT_Large-аас ${Math.round(sec("DPT_Large") / sec("MiDaS_small"))} дахин хурдан тул CPU дээр ч вэбкамерт ашиглаж болно. CPU дээрх хугацаа ачааллаас хамаарч ажиллуулалт бүрт өөр гардаг.`);
const rows = [["Загвар", "Encoder", "Параметр"].map((t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } }))];
const enc = { DPT_Large: "ViT-L/16", DPT_Hybrid: "ResNet-50 + ViT-B", MiDaS_small: "EfficientNet-Lite3" };
MODELS.forEach((m) => rows.push([m, enc[m], `${Math.round(Number(speed[m].params_M))} сая`]));
s.addTable(rows, { x: 0.5, y: 1.5, w: 4.6, colW: [1.45, 1.95, 1.2], fontSize: 13, color: C.text1,
  border: { type: "solid", pt: 0.5, color: "D1D5DB" }, rowH: 0.45, valign: "middle", objectName: "Model table" });
text(s, "DPT загварууд 384, MiDaS_small 256 пикселийн оролттой.",
  { x: 0.5, y: 3.5, w: 4.6, h: 0.4, fontSize: 12, color: "6B7280", objectName: "Table note" });
s.addChart(pres.charts.BAR, [{ name: "секунд", labels: MODELS, values: MODELS.map(sec) }], {
  x: 5.4, y: 1.2, w: 4.1, h: 3.8, barDir: "col", showTitle: true, title: "Нэг зурагт зарцуулах хугацаа, с (CPU)",
  titleFontSize: 13, titleColor: HEX.dk2, titleFontFace: "+mn-lt", chartColors: [HEX.accent3, HEX.accent2, HEX.accent1],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt",
  dataLabelColor: HEX.dk1, catAxisLabelColor: "6B7280", valAxisLabelColor: "6B7280", catAxisLabelFontFace: "+mn-lt",
  valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "E5E7EB", size: 0.5 },
  catGridLine: { style: "none" }, showLegend: false, invertedColors: [HEX.accent3, HEX.accent2, HEX.accent1], objectName: "Speed chart",
});

// 5 ---------------------------------------------------------------- чанар
s = slide("CONTENT", "Нарийн зүйлс дээр ялгаа гарна",
  "Ердийн зургууд дээр гурвуулаа үндсэн бүтцийг зөв гаргасан. Ялгаа нарийн зүйлс дээр гарна: DPT загварууд цанын саваа, цонхны хүрээ, торон хашааны утас бүрийг ялгасан бол MiDaS_small эдгээрийг бүдгэрүүлж, лемур болон хашааг нэг толбо болгосон.");
["Оролт", ...MODELS].forEach((t, i) => text(s, t, { x: 0.8 + i * 2.13, y: 1.05, w: 2.0, h: 0.3, fontSize: 13, bold: true,
  align: "center", color: C.text2, objectName: `Column ${i}` }));
s.addImage({ path: A("quality.jpg"), x: 0.8, y: 1.4, w: 8.4, h: 4.078, objectName: "Quality grid" });

// 6 ---------------------------------------------------------------- NYU тоо
s = slide("CONTENT", "NYU Depth V2: бодит гүнтэй харьцуулахад",
  `Kinect-ээр гүнийг нь хэмжсэн NYU-ийн 30 test зураг дээр үнэлсэн. Зураг бүрт s, t-г хамгийн бага квадратын аргаар тааруулаад метр рүү хөрвүүлсэн. Тогтмол гүнтэй суурь аргын алдаа ${err(BASE)}% байхад DPT_Large ${err("DPT_Large")}% гарсан. Өгүүлэлд 8.32 ба 8.69% гэж өгсөн тоотой ойролцоо байгаа нь үнэлгээ зөв хийгдсэнийг харуулна. Large, Hybrid хоёрын ялгаа бага: 30 зургийн 15-д нь л Large илүү байсан.`);
text(s, "Бодит гүнээс 1.25 дахинаас их зөрсөн пикселийн хувь (бага нь сайн)",
  { x: 0.5, y: 1.15, w: 9, h: 0.4, fontSize: 14, color: "6B7280", objectName: "Stat subtitle" });
[[BASE, HEX.accent5, "суурь арга"], ["DPT_Large", HEX.accent3, "өгүүлэлд 8.32%"],
 ["DPT_Hybrid", HEX.accent2, "өгүүлэлд 8.69%"], ["MiDaS_small", HEX.accent1, ""]].forEach(([m, col, note], i) => {
  const x = 0.5 + i * 2.3;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.75, w: 2.05, h: 2.3, rectRadius: 0.1,
    fill: { color: C.background2 }, line: { type: "none" }, objectName: `Stat ${i} card` });
  text(s, `${err(m)}%`, { x, y: 1.95, w: 2.05, h: 0.95, fontSize: 40, bold: true, align: "center", color: col,
    fontFace: "Cambria", valign: "middle", objectName: `Stat ${i} value` });
  text(s, m, { x, y: 2.95, w: 2.05, h: 0.4, fontSize: 15, bold: true, align: "center", color: C.text2, objectName: `Stat ${i} label` });
  text(s, note || " ", { x, y: 3.35, w: 2.05, h: 0.35, fontSize: 12, align: "center", color: "6B7280", objectName: `Stat ${i} note` });
});
text(s, bulletsOf([
  "Албан ёсны 654 test зургаас жигд сонгосон 30 зураг, zero-shot (NYU сургалтад ороогүй)",
  "Зураг бүрт s, t-г хамгийн бага квадратын аргаар тааруулсны дараа хэмжсэн",
]), { x: 0.5, y: 4.3, w: 9, h: 0.8, fontSize: 13, objectName: "NYU notes" });

// 7 ---------------------------------------------------------------- NYU жишээ
s = slide("CONTENT", "Алдаа ирмэг, хол тавиур дээр төвлөрдөг",
  "Дээд мөрөнд хамгийн сайн, доод мөрөнд хамгийн муу зураг байна. Бодит гүн дээрх цагаан нь мэдрэгч хэмжээгүй хэсэг. Алдааны зурагт улаан нь их алдаа. Хамгийн муу нь олон цүнх, тавиуртай дэлгүүр. Загвар хол тавиурыг бодит байдлаас ойр гэж таасан.");
s.addImage({ path: A("nyu_examples.jpg"), x: 0.5, y: 1.2, w: 9.0, h: 2.834, objectName: "NYU examples" });
text(s, bulletsOf([
  "Хамгийн сайн нь хавтгай хана, самбартай энгийн зураг (AbsRel 0.015–0.030)",
  "Хамгийн муу нь олон жижиг биет, тавиуртай дэлгүүрийн зураг (AbsRel 0.22–0.27)",
]), { x: 0.5, y: 4.25, w: 9, h: 0.9, fontSize: 14, objectName: "NYU example notes" });

// 8 ---------------------------------------------------------------- алдаа
s = slide("CONTENT", "Загварыг хуурах нь",
  "Загвар гүнийг шинж тэмдгээс таадаг тул шинж тэмдэг хуурамч бол алдана. Толь, шил, усны ойлтыг жинхэнэ орон зай гэж харсан. Хананд зурсан бүрээг хананаас цухуйсан биет гэж харсан. Тиймээс толь, шилтэй орчинд ажиллах роботод MiDaS-ийн гаралтыг дангаар нь итгэж болохгүй.");
s.addImage({ path: A("failures.jpg"), x: 0.5, y: 1.15, w: 3.17, h: 4.19, objectName: "Failure grid" });
const fails = [
  ["Толь", "Толинд туссан өрөөг ханан цаана үргэлжилсэн гүн орон зай гэж харсан"],
  ["Шилэн фасад", "Тэнгэр туссан шилүүдийг хол тэнгэр мэт харанхуйгаар будсан"],
  ["Ус", "Уснаас ойсон овоохой, ууланд жинхэнэ биет шиг ойрын гүн өгсөн"],
  ["Ханын зураг", "Зурсан бүрээг хананаас цухуйсан биет гэж харсан"],
];
fails.forEach(([h, b], i) => {
  const y = 1.15 + i * 1.06;
  text(s, [{ text: h, options: { bold: true, color: C.accent2, breakLine: true, fontSize: 15 } }, { text: b, options: { fontSize: 13 } }],
    { x: 4.0, y: y + 0.12, w: 5.5, h: 0.85, objectName: `Failure ${i}` });
});

// 9 ---------------------------------------------------------------- 3D
section("Хэрэглээ");
s = slide("CONTENT", "Хэрэглээ 1: depth map-аас 3D point cloud",
  "Пиксел бүрийг pinhole камерын загвараар 3D цэг болгосон. Масштаб мэдэгдэхгүй тул гүнийг 1-10 нэгжийн муж руу, харах өнцгийг 60 градус гэж таамагласан. Эхэндээ тэнгэр хана шиг босоод гарч байсан. Захын цөөн пикселийн бага утгаас болсон тул 2 дахь перцентилийг ашиглаж зассан. Дээрээс харахад гэрийн муруй хана тод харагдаж байна.");
s.addImage({ path: A("pointcloud_ger.jpg"), x: 0.5, y: 1.15, w: 9.0, h: 2.88, objectName: "Point cloud" });
text(s, bulletsOf([
  "Масштаб мэдэгдэхгүй тул 1-10 нэгжийн гүн, 60° харах өнцгийг таамагласан",
  "Дээрээс харахад гэрийн муруй хана харагдана. Ирмэг дээр \"нисдэг\" цэгүүд гарсан",
]), { x: 0.5, y: 4.2, w: 9, h: 0.9, fontSize: 14, objectName: "Point cloud notes" });

// 10 --------------------------------------------------------------- bokeh
s = slide("CONTENT", "Хэрэглээ 2: арын фон бүдгэрүүлэх",
  "Фокусын цэгийн гүнээс хэр зөрж байгаагаар пиксел бүрийн бүдгэрлийг тогтоосон. Энгийн blur хэрэглэхэд тод хүний өнгө фон руу нэвчдэг тул жинтэй blur ашигласан. Хашааны зураг дээр хашаа лемуртай ойролцоо гүнд байгаа тул тод үлдсэн. Хоёр биет ойрхон бол гүнээр салгахад хэцүү.");
s.addImage({ path: A("bokeh.jpg"), x: 0.5, y: 1.15, w: 5.98, h: 4.1, objectName: "Bokeh grid" });
text(s, bulletsOf([
  "Фокусын цэгийн гүнээс зөрөх тусам илүү бүдгэрүүлнэ",
  "Тод биетийн өнгө фон руу нэвчихгүйн тулд жинтэй Gaussian blur ашигласан",
  "Хашаа лемуртай ойролцоо гүнд байгаа тул тод үлдсэн",
]), { x: 6.8, y: 1.3, w: 2.7, h: 3.8, fontSize: 14, objectName: "Bokeh notes" });

// 11 --------------------------------------------------------------- дүгнэлт
section("Дүгнэлт");
s = slide("TITLE_DARK", "Дүгнэлт",
  "Гурван гол дүгнэлт. Нэгдүгээрт, DPT загварууд NYU дээр өгүүллийнхтэй ойролцоо нарийвчлал гаргасан. Хоёрдугаарт, DPT_Hybrid чанараараа Large-тай бараг ижил боловч хоёр дахин хурдан тул хамгийн тохиромжтой. Гуравдугаарт, ойлт, хананд зурсан 3D зурагт бүх загвар хууртдаг. Код, үр дүн GitHub дээр байгаа. Анхаарал тавьсанд баярлалаа.");
s.addText("github.com/Tugu8/Computeriin-haraa", { placeholder: "body" });
const takeaways = [
  [`${err("DPT_Large")}%`, "DPT_Large-ийн NYU дээрх алдаа. Өгүүлэлд 8.32%"],
  ["×2", "DPT_Hybrid-ийн чанар бараг ижил, хурд нь 2 дахин"],
  ["4/4", "Толь, шил, ус, ханын зурагт загвар хууртсан"],
];
takeaways.forEach(([big, small], i) => {
  const x = 0.6 + i * 3.0;
  text(s, big, { x, y: 3.05, w: 2.7, h: 0.8, fontSize: 36, bold: true, color: C.accent1, fontFace: "Cambria", objectName: `Takeaway ${i} value` });
  text(s, small, { x, y: 3.9, w: 2.6, h: 0.9, fontSize: 14, color: C.background1, objectName: `Takeaway ${i} text` });
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  // pptxgenjs theme-ийн өнгийг бичдэггүй. apply_theme.js байвал өнгийг нь оруулна,
  // байхгүй бол Office-ийн стандарт өнгөөр харагдана.
  if (process.env.PPTX_SKILL) {
    const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
    await applyTheme(OUT, THEME);
  }
  console.log("saved", OUT);
})();
