export function processar(rgba, w, h, limiar) {
  const gray = new Uint8ClampedArray(w * h),
    edge = new Uint8ClampedArray(w * h),
    mask = new Uint8ClampedArray(w * h);
  for (let i = 0; i < w * h; i++) {
    gray[i] =
      0.299 * rgba[4 * i] + 0.587 * rgba[4 * i + 1] + 0.114 * rgba[4 * i + 2];
    mask[i] = gray[i] > limiar ? 255 : 0;
  }
  for (let y = 1; y < h - 1; y++)
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const sx =
        gray[i - w + 1] +
        2 * gray[i + 1] +
        gray[i + w + 1] -
        gray[i - w - 1] -
        2 * gray[i - 1] -
        gray[i + w - 1];
      const sy =
        gray[i + w - 1] +
        2 * gray[i + w] +
        gray[i + w + 1] -
        gray[i - w - 1] -
        2 * gray[i - w] -
        gray[i - w + 1];
      edge[i] = Math.hypot(sx, sy);
    }
  return { gray, edge, mask };
}
// Otsu sobre a faixa central do recorte, onde ficam os caracteres: a moldura
// e a tarja de cima (cidade ou Mercosul) não puxam o limiar.
export function otsu(gray, w, h) {
  const hist = new Array(256).fill(0);
  let n = 0,
    soma = 0;
  for (let y = (h * 0.3) | 0; y < h * 0.9; y++)
    for (let x = (w * 0.05) | 0; x < w * 0.95; x++) {
      const g = gray[y * w + x];
      hist[g]++;
      soma += g;
      n++;
    }
  let escuros = 0,
    somaEscuros = 0,
    melhor = 0,
    limiar = 127;
  for (let t = 0; t < 256; t++) {
    escuros += hist[t];
    somaEscuros += t * hist[t];
    const claros = n - escuros;
    if (!escuros || !claros) continue;
    const d = somaEscuros / escuros - (soma - somaEscuros) / claros;
    if (escuros * claros * d * d > melhor) {
      melhor = escuros * claros * d * d;
      limiar = t;
    }
  }
  return limiar;
}
export const valida = (s) => /^[A-Z]{3}[0-9][A-Z0-9][0-9]{2}$/.test(s);
export function passar(estacionados, placa) {
  if (!valida(placa)) throw Error("Confira as 7 posições da placa.");
  if (estacionados.has(placa)) {
    estacionados.delete(placa);
    return "Saída";
  }
  estacionados.add(placa);
  return "Entrada";
}

// Componentes escuros compatíveis com um caractere. Os limites são os de
// src/config.py (altura relativa, razão largura/altura e área mínima).
export function segmentar(mask, w, h) {
  const visto = new Uint8Array(w * h),
    caixas = [];
  for (let inicio = 0; inicio < w * h; inicio++) {
    if (mask[inicio] || visto[inicio]) continue;
    const pilha = [inicio],
      pixels = [];
    visto[inicio] = 1;
    let x0 = w,
      x1 = 0,
      y0 = h,
      y1 = 0;
    while (pilha.length) {
      const i = pilha.pop(),
        x = i % w,
        y = (i / w) | 0;
      pixels.push(i);
      x0 = Math.min(x0, x);
      x1 = Math.max(x1, x);
      y0 = Math.min(y0, y);
      y1 = Math.max(y1, y);
      for (let dy = -1; dy <= 1; dy++)
        for (let dx = -1; dx <= 1; dx++) {
          const nx = x + dx,
            ny = y + dy,
            n = ny * w + nx;
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          if (mask[n] || visto[n]) continue;
          visto[n] = 1;
          pilha.push(n);
        }
    }
    const cw = x1 - x0 + 1,
      ch = y1 - y0 + 1;
    if (pixels.length < 15 || ch < 0.35 * h || ch > 0.95 * h) continue;
    if (cw / ch < 0.05 || cw / ch > 1.2) continue;
    caixas.push({ x: x0, y: y0, w: cw, h: ch, pixels });
  }
  return caixas.sort((a, b) => a.x - b.x);
}

// Retângulo que envolve os caracteres segmentados, com folga. Com menos de 4
// não dá para saber onde está a linha, e fica a imagem inteira.
export function faixa(caixas, w, h, folga = 0.15) {
  if (caixas.length < 4) return { x: 0, y: 0, w, h };
  const x0 = Math.min(...caixas.map((c) => c.x)),
    x1 = Math.max(...caixas.map((c) => c.x + c.w)),
    y0 = Math.min(...caixas.map((c) => c.y)),
    y1 = Math.max(...caixas.map((c) => c.y + c.h)),
    m = (y1 - y0) * folga,
    x = Math.max(0, x0 - m),
    y = Math.max(0, y0 - m);
  return { x, y, w: Math.min(w, x1 + m) - x, h: Math.min(h, y1 + m) - y };
}

const LETRA = { 0: "O", 1: "I", 2: "Z", 4: "A", 5: "S", 6: "G", 7: "T", 8: "B" };
const DIGITO = { O: 0, I: 1, Z: 2, A: 4, S: 5, G: 6, T: 7, B: 8, D: 0, Q: 0 };
// Mesma regra posicional de src/reconhecimento.py, sem classificar o layout:
// a 5ª posição pode ser letra ou dígito e fica como foi lida.
export function corrigir(texto) {
  if (texto.length !== 7) return texto;
  return [...texto]
    .map((c, i) => (i < 3 ? (LETRA[c] ?? c) : i === 4 ? c : (DIGITO[c] ?? c)))
    .join("");
}

// Escolha automática: a primeira leitura com formato de placa, na ordem dada;
// se nenhuma tiver, a primeira com 7 posições; se nenhuma, a primeira.
export function escolher(leituras) {
  return (
    leituras.find((l) => valida(l.value)) ??
    leituras.find((l) => l.value.length === 7) ??
    leituras[0]
  );
}

// dataset/anotacoes.csv: caminho_imagem,x,y,w,h,texto_placa
export function lerAnotacoes(csv) {
  return csv
    .trim()
    .split("\n")
    .slice(1)
    .map((linha) => {
      const [caminho, x, y, w, h, placa] = linha.trim().split(",");
      const arquivo = caminho.split("/").pop();
      return {
        arquivo,
        tipo: arquivo.startsWith("N") ? "Mercosul" : "antiga",
        placa,
        crop: { x: +x, y: +y, w: +w, h: +h },
      };
    });
}

export function medir(amostras) {
  let exatas = 0,
    certos = 0,
    lidos = 0,
    total = 0,
    ms = 0;
  for (const a of amostras) {
    exatas += a.value === a.truth;
    certos += [...a.truth].filter((c, i) => a.value[i] === c).length;
    lidos += a.value.length;
    total += a.truth.length;
    ms += a.ms;
  }
  const n = amostras.length;
  return {
    n,
    exatas,
    acuracia: total ? certos / total : 0,
    precisao: lidos ? certos / lidos : 0,
    ms: n ? Math.round(ms / n) : 0,
  };
}
