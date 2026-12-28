import { createWorker, PSM } from "tesseract.js";
import {
  corrigir,
  escolher,
  faixa,
  lerAnotacoes,
  medir,
  otsu,
  passar,
  processar,
  segmentar,
} from "./vision.mjs";
import anotacoes from "../dataset/anotacoes.csv";
const $ = (id) => document.getElementById(id),
  video = document.querySelector("video");
const w = 560,
  h = 142;
function canvas(c = document.createElement("canvas")) {
  c.width = w;
  c.height = h;
  return c.getContext("2d", { willReadFrequently: true });
}
const source = canvas(),
  raw = canvas(),
  // documento aberto no editor e o que aparece na tela
  scene = document.createElement("canvas"),
  sceneCtx = scene.getContext("2d", { willReadFrequently: true }),
  stage = $("raw"),
  stageCtx = stage.getContext("2d");
const LAYERS = [
  "Original",
  "Tons de cinza",
  "Bordas (Sobel)",
  "Binarização",
  "Segmentação",
];
let layer = 0;
const layers = LAYERS.map((t, i) => {
  const c = canvas(),
    b = document.createElement("button");
  b.type = "button";
  b.className = "ly";
  b.append(c.canvas, t);
  b.onclick = () => pickLayer(i);
  $("steps").append(b);
  return c;
});
const views = layers.slice(1);
function pickLayer(i) {
  layer = i;
  $("steps")
    .querySelectorAll("button")
    .forEach((b, j) => b.setAttribute("aria-pressed", j === i));
  paintStage();
}
const photos = lerAnotacoes(anotacoes);
// abre numa foto que o leitor acerta; a bateria lê todas, na ordem do arquivo
const OPEN = Math.max(
  0,
  photos.findIndex((p) => p.placa === "EUL0433"),
);
let index = OPEN,
  version = 0,
  opening = 0,
  latest = [],
  chars = [],
  gray,
  mask,
  truth = null,
  photo = null, // foto do projeto aberta, ou null (envio e câmera)
  autoLevel = true,
  videoUrl,
  worker;
let crop = { x: 0, y: 0, w, h },
  zoom = 1;
// maior área com a proporção da linha de caracteres, no centro
function center() {
  const cw = Math.min(scene.width, (scene.height * w) / h),
    ch = (cw * h) / w;
  crop = { x: (scene.width - cw) / 2, y: (scene.height - ch) / 2, w: cw, h: ch };
}
function cut() {
  source.imageSmoothingQuality = "high";
  source.fillStyle = "#fff";
  source.fillRect(0, 0, w, h);
  source.drawImage(scene, crop.x, crop.y, crop.w, crop.h, 0, 0, w, h);
  render();
}
const loaded = new Map();
async function load(p) {
  if (!loaded.has(p.arquivo)) {
    const img = new Image();
    img.src = "fotos/" + p.arquivo;
    loaded.set(
      p.arquivo,
      img.decode().then(
        () => img,
        (e) => {
          loaded.delete(p.arquivo);
          throw e;
        },
      ),
    );
  }
  return loaded.get(p.arquivo);
}
function setTruth(value) {
  truth = value;
  $("truth").textContent = value ? "Placa real: " + value : "";
}
// Abre a foto aberta por último, com o recorte anotado à mão. Devolve false se
// outra imagem foi pedida enquanto esta carregava.
async function sample() {
  stop();
  const mine = ++opening,
    p = photos[index];
  let img;
  try {
    img = await load(p);
  } catch {
    if (mine === opening) $("status").textContent = "A foto não carregou.";
    return false;
  }
  if (mine !== opening) return false;
  photo = p;
  setTruth(p.placa);
  openScene(img, img.naturalWidth, img.naturalHeight);
  crop = { ...p.crop };
  $("tabFile").textContent = p.arquivo;
  cut();
  for (const b of $("photos").querySelectorAll("button"))
    b.setAttribute("aria-current", b.dataset.file === p.arquivo);
  return true;
}
function openScene(img, x, y) {
  const k = Math.min(1, 2400 / Math.max(x, y));
  scene.width = Math.round(x * k);
  scene.height = Math.round(y * k);
  sceneCtx.drawImage(img, 0, 0, scene.width, scene.height);
  $("frame").style.setProperty("--ratio", scene.width / scene.height);
}
function paintStage() {
  // fotos pequenas são ampliadas para a camada aplicada no recorte não sumir
  const k = Math.max(1, 1440 / scene.width),
    sw = Math.round(scene.width * k),
    sh = Math.round(scene.height * k);
  if (stage.width !== sw || stage.height !== sh) {
    stage.width = sw;
    stage.height = sh;
  }
  stageCtx.drawImage(scene, 0, 0, sw, sh);
  stageCtx.drawImage(
    layers[layer].canvas,
    crop.x * k,
    crop.y * k,
    crop.w * k,
    crop.h * k,
  );
  const sel = $("sel").style;
  sel.left = (100 * crop.x) / scene.width + "%";
  sel.top = (100 * crop.y) / scene.height + "%";
  sel.width = (100 * crop.w) / scene.width + "%";
  sel.height = (100 * crop.h) / scene.height + "%";
  for (const k of ["x", "y", "w", "h"])
    $("crop-" + k).textContent = Math.round(crop[k]);
}
function render() {
  latest = [];
  version++;
  $("results").replaceChildren();
  $("plate").value = "";
  $("status").textContent = "";
  raw.save();
  raw.filter =
    "brightness(" + $("light").value + "%) blur(" + $("blur").value + "px)";
  raw.drawImage(source.canvas, 0, 0);
  raw.restore();
  const shade = raw.createLinearGradient(0, 0, w, 0);
  shade.addColorStop(0.2, "#0000");
  shade.addColorStop(1, "rgba(0,0,0," + $("shadow").value / 100 + ")");
  raw.fillStyle = shade;
  raw.fillRect(0, 0, w, h);
  raw.strokeStyle = "#bcd9f080";
  raw.lineWidth = 2;
  for (let i = 0; i < +$("rain").value * 3; i++) {
    const x = (i * 311) % w,
      y = (i * 53) % h;
    raw.beginPath();
    raw.moveTo(x, y);
    raw.lineTo(x - 8, y + 20);
    raw.stroke();
  }
  layers[0].drawImage(raw.canvas, 0, 0);
  const data = raw.getImageData(0, 0, w, h);
  if (autoLevel)
    $("threshold").value = otsu(
      processar(data.data, w, h, 0).gray,
      w,
      h,
    );
  const result = processar(data.data, w, h, +$("threshold").value),
    { edge } = result;
  ({ gray, mask } = result);
  [gray, edge, mask, mask].forEach((arr, j) => {
    for (let i = 0; i < arr.length; i++)
      data.data.fill(arr[i], i * 4, i * 4 + 3);
    views[j].putImageData(data, 0, 0);
  });
  const seg = views[3];
  seg.strokeStyle = "#008c78";
  seg.lineWidth = 3;
  chars = segmentar(mask, w, h);
  for (const c of chars) seg.strokeRect(c.x, c.y, c.w, c.h);
  $("count").textContent = chars.length + " de 7 caracteres segmentados";
  for (const range of document.querySelectorAll("[type=range]"))
    range.previousElementSibling.textContent =
      range.value +
      (range.id === "threshold" && autoLevel ? " (automático)" : "");
  paintStage();
}
// A linha que vai para o Tesseract: só a faixa dos caracteres segmentados,
// com 64 px de altura e borda branca.
function line(values, box) {
  const full = canvas(),
    data = full.createImageData(w, h),
    out = document.createElement("canvas");
  for (let i = 0; i < values.length; i++)
    data.data.set([values[i], values[i], values[i], 255], i * 4);
  full.putImageData(data, 0, 0);
  out.width = Math.round((box.w * 64) / box.h) + 40;
  out.height = 104;
  const ctx = out.getContext("2d");
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, out.width, out.height);
  ctx.drawImage(
    full.canvas,
    box.x,
    box.y,
    box.w,
    box.h,
    20,
    20,
    out.width - 40,
    64,
  );
  return out;
}
// Um caractere por imagem, com margem. O Python usa 64 px de altura; aqui o
// Tesseract.js acertou mais com 32 px.
function glyph(c) {
  const k = 32 / c.h,
    small = document.createElement("canvas"),
    out = document.createElement("canvas");
  small.width = c.w;
  small.height = c.h;
  const sctx = small.getContext("2d"),
    data = sctx.createImageData(c.w, c.h);
  data.data.fill(255);
  for (const i of c.pixels) {
    const o = ((((i / w) | 0) - c.y) * c.w + (i % w) - c.x) * 4;
    data.data.fill(0, o, o + 3);
  }
  sctx.putImageData(data, 0, 0);
  out.width = Math.round(c.w * k) + 20;
  out.height = 52;
  const octx = out.getContext("2d");
  octx.fillStyle = "#fff";
  octx.fillRect(0, 0, out.width, out.height);
  octx.drawImage(small, 10, 10, c.w * k, 32);
  return out;
}
function go(i) {
  index = (i + photos.length) % photos.length;
  return sample();
}
$("sample").onclick = () => go(index + 1);
document.querySelectorAll("[type=range]").forEach(
  (i) =>
    (i.oninput = () => {
      if (i.id === "threshold") autoLevel = false;
      render();
    }),
);
function stop() {
  video.pause();
  video.srcObject?.getTracks().forEach((t) => t.stop());
  video.srcObject = null;
  video.removeAttribute("src");
  if (videoUrl) URL.revokeObjectURL(videoUrl);
  videoUrl = null;
  video.hidden = true;
  video.controls = false;
  $("shot").hidden = true;
  $("frame").hidden = false;
}
async function show() {
  video.hidden = false;
  $("frame").hidden = true;
  $("tabFile").textContent = "câmera";
  $("shot").hidden = false;
  await video.play();
}
function capture(img, x, y) {
  openScene(img, x, y);
  center();
  cut();
}
// daqui em diante não é mais uma foto do projeto
function leave() {
  stop();
  opening++;
  photo = null;
  setTruth(null);
}
$("file").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  leave();
  try {
    if (file.type.startsWith("video/")) {
      videoUrl = video.src = URL.createObjectURL(file);
      video.controls = true;
      await show();
    } else {
      const img = await createImageBitmap(file);
      capture(img, img.width, img.height);
      $("tabFile").textContent = file.name;
      img.close();
    }
  } catch {
    stop();
    $("status").textContent = "Arquivo inválido.";
  }
  e.target.value = "";
};
window.addEventListener("pagehide", () => {
  stop();
  worker?.then((x) => x.terminate());
  worker = null;
});
$("cam").onclick = async () => {
  leave();
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" },
    });
    await show();
  } catch {
    stop();
    $("status").textContent =
      "Câmera indisponível. Abra um arquivo ou use uma foto do projeto.";
  }
};
$("shot").onclick = () => {
  if (!video.videoWidth) return;
  capture(video, video.videoWidth, video.videoHeight);
  stop();
  $("tabFile").textContent = "quadro.png";
};
const METHODS = ["Cinza", "Binarização", "Por caractere"];
const clean = (t) => t.replace(/[^A-Z0-9]/g, "");
async function engine() {
  const url = new URL("./", location.href).href;
  worker ??= createWorker("eng", 1, {
    workerPath: url + "worker.min.js",
    corePath: url,
    langPath: url,
  });
  try {
    return await worker;
  } catch (e) {
    worker = null;
    throw e;
  }
}
async function recognize(ocr, image, mode) {
  await ocr.setParameters({
    tessedit_pageseg_mode: mode,
    tessedit_char_whitelist: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
  });
  const { data } = await ocr.recognize(image, {}, { text: true, blocks: true });
  return data;
}
const symbolsOf = (data) =>
  (data.blocks || []).flatMap((b) =>
    b.paragraphs.flatMap((p) =>
      p.lines.flatMap((l) => l.words.flatMap((w) => w.symbols)),
    ),
  );
// Lê o que está nas telas agora, pelos três caminhos.
async function compare() {
  const ocr = await engine();
  // Imagens montadas antes de ler: mexer nos controles não mistura quadros.
  const box = faixa(chars, w, h),
    images = [line(gray, box), line(mask, box)],
    glyphs = chars.map(glyph),
    out = [];
  for (const [i, image] of images.entries()) {
    const start = performance.now(),
      data = await recognize(ocr, image, PSM.SINGLE_LINE),
      value = corrigir(clean(data.text)),
      symbols = symbolsOf(data);
    out.push({
      name: METHODS[i],
      value,
      ms: Math.round(performance.now() - start),
      symbols:
        symbols.length === value.length
          ? symbols.map((x, j) => ({ text: value[j], confidence: x.confidence }))
          : symbols,
      confidence: data.confidence,
    });
  }
  const start = performance.now(),
    symbols = [];
  for (const image of glyphs) {
    const data = await recognize(ocr, image, PSM.SINGLE_CHAR);
    symbols.push({
      text: clean(data.text)[0] || "?",
      confidence: data.confidence,
    });
  }
  const value = corrigir(symbols.map((x) => x.text).join(""));
  out.push({
    name: METHODS[2],
    value,
    ms: Math.round(performance.now() - start),
    symbols: symbols.map((x, i) => ({ ...x, text: value[i] })),
    confidence: symbols.length === 7 ? mean(symbols) : 0,
  });
  return out;
}
const mean = (a) => a.reduce((n, x) => n + x.confidence, 0) / a.length;
const AUTO = "Automática";
// Preferência da escolha automática: linha binarizada, cinza, por caractere.
function automatic(reads) {
  const [cinza, bin, glyphsRead] = reads;
  return { ...escolher([bin, cinza, glyphsRead]), name: AUTO };
}
const hits = (value, real) =>
  [...real].filter((c, i) => value[i] === c).length;
function busy(on) {
  document.body.classList.toggle("busy", on);
  for (const id of ["read", "bench"]) $(id).disabled = on;
}
$("read").onclick = async () => {
  const current = version;
  busy(true);
  $("status").textContent = "Lendo localmente…";
  try {
    const reads = await compare();
    if (version !== current) {
      $("status").textContent = "A imagem mudou. Compare de novo.";
      return;
    }
    latest = reads;
    $("results").replaceChildren();
    for (const r of reads) {
      const title = document.createElement("p");
      title.textContent =
        r.name + ", " + r.ms + " ms: " + (r.value || "sem leitura");
      if (truth)
        title.textContent +=
          r.value === truth
            ? " (certa)"
            : " (" + hits(r.value, truth) + " de 7)";
      $("results").append(title);
      r.symbols.forEach((symbol, i) => {
        const cell = document.createElement("span"),
          badge = document.createElement("small");
        badge.textContent = Math.round(symbol.confidence) + "%";
        if (symbol.confidence < 80) badge.className = "low";
        if (truth && symbol.text !== truth[i]) cell.className = "wrong";
        cell.append(symbol.text, badge);
        $("results").append(cell);
      });
    }
    const chosen = reads.find((r) => r.name === $("method").value);
    const best = chosen ?? automatic(reads);
    $("plate").value = best.value.slice(0, 7);
    $("status").textContent = "Revise os caracteres antes de confirmar.";
  } catch (e) {
    $("status").textContent =
      "Falha de leitura. Tente recarregar o laboratório.";
    console.error(e);
  } finally {
    busy(false);
  }
};
const pct = (n) => (100 * n).toFixed(1).replace(".", ",") + "%";
function row(t, cells, tag = "td") {
  const tr = t.insertRow();
  for (const c of cells) {
    const el = document.createElement(tag);
    el.textContent = c;
    tr.append(el);
  }
  return tr;
}
function table(target, samples, names = METHODS) {
  const t = document.createElement("table");
  row(t, ["Método", "Exatas", "Caracteres", "Precisão", "Tempo"], "th");
  for (const name of names) {
    const m = medir(samples.filter((x) => x.name === name));
    if (m.n)
      row(t, [
        name,
        m.exatas + "/" + m.n,
        pct(m.acuracia),
        pct(m.precisao),
        m.ms + " ms",
      ]);
  }
  $(target).replaceChildren(...(samples.length ? [t] : []));
}
// totais por tipo de placa e, embaixo, cada foto com o real ao lado do lido
function report(samples) {
  const groups = [
    ["benchTable", () => true],
    ["benchOld", (x) => x.tipo === "antiga"],
    ["benchNew", (x) => x.tipo === "Mercosul"],
  ];
  for (const [target, keep] of groups)
    table(target, samples.filter(keep), [...METHODS, AUTO]);
  const t = document.createElement("table");
  row(t, ["Foto", "Placa real", "Lido (automática)", "Certos"], "th");
  for (const s of samples.filter((x) => x.name === AUTO)) {
    const tr = row(t, [
      s.file,
      s.truth,
      s.value || "sem leitura",
      hits(s.value, s.truth) + " de 7",
    ]);
    if (s.value !== s.truth) tr.className = "miss";
  }
  $("benchPhotos").replaceChildren(t);
}
$("bench").onclick = async () => {
  busy(true);
  const samples = [],
    back = photo ? index : OPEN;
  try {
    for (let i = 0; i < photos.length; i++) {
      $("status").textContent = $("benchStatus").textContent =
        "Bateria: foto " + (i + 1) + " de " + photos.length;
      const opened = await go(i),
        current = version,
        reads = opened && (await compare());
      if (!opened || version !== current) {
        $("benchStatus").textContent =
          "Bateria interrompida: a imagem mudou ou não carregou.";
        return;
      }
      const p = photos[i];
      samples.push(
        ...[...reads, automatic(reads)].map((r) => ({
          ...r,
          // o tempo da automática é o dos três métodos somados
          ms: r.name === AUTO ? reads.reduce((n, x) => n + x.ms, 0) : r.ms,
          truth: p.placa,
          tipo: p.tipo,
          file: p.arquivo,
        })),
      );
      report(samples);
    }
    $("benchStatus").textContent =
      "Bateria concluída com brilho " +
      $("light").value +
      "%, desfoque " +
      $("blur").value +
      ", chuva " +
      $("rain").value +
      ", sombra " +
      $("shadow").value +
      " e limiar " +
      (autoLevel ? "automático" : $("threshold").value) +
      ".";
    $("status").textContent = "";
  } catch (e) {
    $("benchStatus").textContent = "Falha na bateria. Recarregue a página.";
    console.error(e);
  } finally {
    await go(back);
    busy(false);
  }
};
const lot = new Set(),
  samples = [];
function refresh() {
  $("lot").textContent = !lot.size
    ? "Pátio vazio"
    : lot.size === 1
      ? "1 veículo no pátio"
      : lot.size + " veículos no pátio";
  table("metrics", samples);
}
$("confirm").onclick = () => {
  const v = $("plate").value.trim().toUpperCase();
  try {
    const action = passar(lot, v);
    const li = document.createElement("li");
    li.textContent = [
      new Date().toLocaleTimeString("pt-BR"),
      action,
      v,
      latest
        .map((x) =>
          x.value === v ? "Exata" : (x.value || "Vazio") + " corrigida",
        )
        .join(" / "),
    ]
      .filter(Boolean)
      .join(", ");
    $("history").prepend(li);
    samples.push(...latest.map((x) => ({ ...x, truth: v })));
    latest = [];
    const road = $("road");
    road.classList.remove("open");
    void road.offsetWidth;
    road.classList.add("open");
    $("plate").value = "";
    $("status").textContent = action + " registrada.";
    refresh();
    $("gate").showModal();
  } catch (e) {
    $("status").textContent = e.message;
  }
};
$("clear").onclick = () => {
  samples.length = 0;
  lot.clear();
  $("history").replaceChildren();
  refresh();
};
// ferramentas do editor
let tool = "move",
  drag;
for (const b of document.querySelectorAll("[data-tool]"))
  b.onclick = () => {
    tool = b.dataset.tool;
    for (const other of document.querySelectorAll("[data-tool]"))
      other.setAttribute("aria-pressed", other === b);
    $("frame").dataset.tool = tool;
  };
function point(e) {
  const r = stage.getBoundingClientRect();
  return {
    x: ((e.clientX - r.left) / r.width) * scene.width,
    y: ((e.clientY - r.top) / r.height) * scene.height,
  };
}
const clamp = (v, max) => Math.min(Math.max(v, 0), max);
$("frame").onpointerdown = (e) => {
  const p = point(e);
  drag = {
    ...p,
    crop: { ...crop },
    cx: e.clientX,
    cy: e.clientY,
    left: $("view").scrollLeft,
    top: $("view").scrollTop,
  };
  e.currentTarget.setPointerCapture(e.pointerId);
};
$("frame").onpointermove = (e) => {
  if (!drag) return;
  const p = point(e);
  if (tool === "pan") {
    $("view").scrollLeft = drag.left - (e.clientX - drag.cx);
    $("view").scrollTop = drag.top - (e.clientY - drag.cy);
    return;
  }
  if (tool === "move") {
    crop.x = clamp(drag.crop.x + p.x - drag.x, scene.width - crop.w);
    crop.y = clamp(drag.crop.y + p.y - drag.y, scene.height - crop.h);
  } else {
    const cw = Math.min(
      Math.abs(p.x - drag.x),
      scene.width,
      (scene.height * w) / h,
    );
    if (cw < 20) return;
    const ch = (cw * h) / w;
    crop = {
      x: clamp(Math.min(drag.x, p.x), scene.width - cw),
      y: clamp(Math.min(drag.y, p.y), scene.height - ch),
      w: cw,
      h: ch,
    };
  }
  cut();
};
$("frame").onpointerup = $("frame").onpointercancel = () => (drag = null);
function setZoom(value) {
  zoom = value;
  $("frame").style.setProperty("--zoom", zoom);
  $("zoom").textContent = "Zoom " + zoom * 100 + "%";
}
$("zoomTool").onclick = () => setZoom(zoom === 4 ? 1 : zoom * 2);
$("editTool").onclick = () => $("plate").focus();
function resetTune() {
  autoLevel = true;
  for (const range of document.querySelectorAll("[type=range]"))
    range.value = range.defaultValue;
  render();
}
$("tuneTool").onclick = $("resetTune").onclick = resetTune;
$("recenter").onclick = () => {
  if (photo) crop = { ...photo.crop };
  else center();
  cut();
};
$("tabFile").onclick = () => sample();
$("tabCam").onclick = () => $("cam").click();
$("openFile").onclick = () => $("file").click();
$("next").onclick = () => $("sample").click();
// galeria: as miniaturas só são baixadas quando a lista é aberta
for (const [i, p] of photos.entries()) {
  const b = document.createElement("button"),
    img = document.createElement("img");
  b.type = "button";
  b.dataset.file = p.arquivo;
  img.loading = "lazy";
  img.alt = "";
  img.src = "fotos/" + p.arquivo;
  b.append(img, p.placa);
  b.onclick = () => {
    $("gallery").close();
    go(i);
  };
  $(p.tipo === "antiga" ? "photosOld" : "photosNew").append(b);
}
document.querySelectorAll("[data-layer]").forEach(
  (b) => (b.onclick = () => pickLayer(+b.dataset.layer)),
);
document.querySelectorAll("[data-dialog]").forEach(
  (b) => (b.onclick = () => $(b.dataset.dialog).showModal()),
);
// um menu aberto por vez; escolher um item ou clicar fora fecha
const menus = [...document.querySelectorAll(".menu details")];
document.addEventListener("click", (e) => {
  for (const menu of menus)
    if (!menu.contains(e.target) || e.target.closest("button"))
      menu.open = false;
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") for (const menu of menus) menu.open = false;
});
$("theme").onclick = () => {
  const root = document.documentElement;
  root.dataset.t = root.dataset.t === "dark" ? "light" : "dark";
  try {
    localStorage.setItem("placas-theme", root.dataset.t);
  } catch {}
};
scene.width = w;
scene.height = h;
pickLayer(0);
sample();
