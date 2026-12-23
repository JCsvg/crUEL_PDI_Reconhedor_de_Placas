import { createWorker, PSM } from "tesseract.js";
import {
  corrigir,
  medir,
  passar,
  processar,
  segmentar,
} from "./vision.mjs";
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
  raw = canvas($("raw"));
const views = [
  "Cinza",
  "Bordas (Sobel)",
  "Binarização",
  "Segmentação vertical",
].map((t) => {
  const c = canvas(),
    div = document.createElement("div");
  div.append(t, c.canvas);
  $("steps").append(div);
  return c;
});
const examples = [
  "ABC1D23",
  "XYZ9876",
  "JCS2A34",
  "UEL2B26",
  "PDI4567",
  "QWE8R90",
  "BRA0S17",
  "KLM3051",
];
let index = 0,
  version = 0,
  latest = [],
  chars = [],
  truth = examples[0],
  demo = 0,
  videoUrl,
  worker;
function draw(ctx, text) {
  ctx.fillStyle = "#f7f9f9";
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#090f15";
  ctx.font = "bold 113px monospace";
  ctx.textAlign = "center";
  ctx.fillText(text, w / 2, 111);
}
function sample() {
  stop();
  truth = examples[index];
  draw(source, truth);
  render();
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
  const data = raw.getImageData(0, 0, w, h);
  const { gray, mask, edge } = processar(
    data.data,
    w,
    h,
    +$("threshold").value,
  );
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
}
// Um caractere por imagem, com margem. O Python usa 64 px de altura; aqui o
// Tesseract.js acertou mais com 32 px nas placas sintéticas.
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
$("sample").onclick = () => {
  index = (index + 1) % examples.length;
  sample();
};
document.querySelectorAll("[type=range]").forEach((i) => (i.oninput = render));
function stop() {
  cancelAnimationFrame(demo);
  video.pause();
  video.srcObject?.getTracks().forEach((t) => t.stop());
  video.srcObject = null;
  video.removeAttribute("src");
  if (videoUrl) URL.revokeObjectURL(videoUrl);
  videoUrl = null;
  video.hidden = true;
  video.controls = false;
  $("shot").hidden = true;
}
async function show() {
  video.hidden = false;
  $("shot").hidden = false;
  await video.play();
}
function capture(img, x, y) {
  const width = Math.min(x, (y * w) / h),
    height = (width * h) / w;
  source.drawImage(
    img,
    (x - width) / 2,
    (y - height) / 2,
    width,
    height,
    0,
    0,
    w,
    h,
  );
  render();
}
$("file").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  stop();
  truth = null;
  try {
    if (file.type.startsWith("video/")) {
      videoUrl = video.src = URL.createObjectURL(file);
      video.controls = true;
      await show();
    } else {
      const img = await createImageBitmap(file);
      capture(img, img.width, img.height);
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
  stop();
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" },
    });
    truth = null;
    await show();
  } catch {
    stop();
    $("status").textContent =
      "Câmera indisponível. Abra um recorte ou use o exemplo.";
  }
};
// Vídeo sintético: a placa se aproxima da câmera em um ciclo de 4 s.
$("clip").onclick = async () => {
  stop();
  const scene = canvas().canvas,
    ctx = scene.getContext("2d"),
    plate = canvas().canvas;
  truth = examples[index];
  draw(plate.getContext("2d"), truth);
  const frame = (t) => {
    const k = Math.min(1, 0.3 + (t % 4000) / 3000);
    ctx.fillStyle = "#38444c";
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(plate, (w * (1 - k)) / 2, (h * (1 - k)) / 2, w * k, h * k);
    demo = requestAnimationFrame(frame);
  };
  frame(0);
  video.srcObject = scene.captureStream(30);
  await show();
};
$("shot").onclick = () => {
  if (!video.videoWidth) return;
  capture(video, video.videoWidth, video.videoHeight);
  stop();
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
// Lê o que está nas telas agora, pelos três caminhos.
async function compare() {
  const ocr = await engine();
  // Cópias: mexer nos controles durante a leitura não mistura quadros.
  const images = [views[0], views[2]].map((v) => {
    const copy = canvas();
    copy.drawImage(v.canvas, 0, 0);
    return copy.canvas;
  });
  const glyphs = chars.map(glyph),
    out = [];
  for (const [i, image] of images.entries()) {
    const start = performance.now(),
      data = await recognize(ocr, image, PSM.SINGLE_LINE);
    out.push({
      name: METHODS[i],
      value: clean(data.text),
      ms: Math.round(performance.now() - start),
      symbols: (data.blocks || []).flatMap((b) =>
        b.paragraphs.flatMap((p) =>
          p.lines.flatMap((l) => l.words.flatMap((w) => w.symbols)),
        ),
      ),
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
function busy(on) {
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
      $("results").append(title);
      for (const symbol of r.symbols) {
        const cell = document.createElement("span"),
          badge = document.createElement("small");
        badge.textContent = Math.round(symbol.confidence) + "%";
        if (symbol.confidence < 80) badge.className = "low";
        cell.append(symbol.text, badge);
        $("results").append(cell);
      }
    }
    const best = reads
      .slice()
      .sort(
        (a, b) =>
          (b.value.length === 7) - (a.value.length === 7) ||
          b.confidence - a.confidence,
      )[0];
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
function table(target, samples) {
  const t = document.createElement("table"),
    pct = (n) => (100 * n).toFixed(1).replace(".", ",") + "%";
  const row = (cells, tag = "td") => {
    const tr = t.insertRow();
    for (const c of cells) {
      const el = document.createElement(tag);
      el.textContent = c;
      tr.append(el);
    }
  };
  row(["Método", "Exatas", "Caracteres", "Precisão", "Tempo"], "th");
  for (const name of METHODS) {
    const m = medir(samples.filter((x) => x.name === name));
    if (m.n)
      row([
        name,
        m.exatas + "/" + m.n,
        pct(m.acuracia),
        pct(m.precisao),
        m.ms + " ms",
      ]);
  }
  $(target).replaceChildren(...(samples.length ? [t] : []));
}
$("bench").onclick = async () => {
  busy(true);
  const samples = [];
  try {
    for (index = 0; index < examples.length; index++) {
      $("status").textContent = $("benchStatus").textContent =
        "Bateria: placa " + (index + 1) + " de " + examples.length;
      sample();
      const current = version,
        reads = await compare();
      if (version !== current) {
        $("benchStatus").textContent =
          "Bateria interrompida: a imagem mudou durante a leitura.";
        return;
      }
      samples.push(...reads.map((r) => ({ ...r, truth })));
      table("benchTable", samples);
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
      $("threshold").value +
      ".";
    $("status").textContent = "";
  } catch (e) {
    $("benchStatus").textContent = "Falha na bateria. Recarregue a página.";
    console.error(e);
  } finally {
    index = 0;
    sample();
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
sample();
