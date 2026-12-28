import assert from "node:assert/strict";
import { test } from "node:test";
import {
  valida,
  processar,
  passar,
  segmentar,
  corrigir,
  medir,
  otsu,
  faixa,
  escolher,
  lerAnotacoes,
} from "./vision.mjs";
import { existsSync, readFileSync } from "node:fs";
test("placas dos dois padrões", () => {
  assert.ok(valida("ABC1234"));
  assert.ok(valida("ABC1A23"));
  assert.ok(!valida("ABC1A2Z"));
});
test("imagem uniforme sem bordas e com contraste", () => {
  const m = processar(new Uint8Array(36).fill(100), 3, 3, 99);
  assert.equal(m.edge[4], 0);
  assert.equal(m.mask[4], 255);
});
test("cancela só registra a confirmação válida", () => {
  const s = new Set();
  assert.throws(() => passar(s, "X"));
  assert.equal(passar(s, "ABC1234"), "Entrada");
  assert.equal(passar(s, "ABC1234"), "Saída");
  assert.equal(s.size, 0);
});

test("segmenta componentes da esquerda para a direita e descarta ruído", () => {
  const w = 30,
    h = 10,
    mask = new Uint8Array(w * h).fill(255);
  for (const x0 of [15, 3])
    for (let y = 2; y < 8; y++)
      for (let x = x0; x < x0 + 3; x++) mask[y * w + x] = 0;
  mask[w * 5 + 25] = 0;
  assert.deepEqual(
    segmentar(mask, w, h).map((c) => [c.x, c.w, c.h]),
    [
      [3, 3, 6],
      [15, 3, 6],
    ],
  );
});
test("correção posicional preserva a 5ª posição e leituras incompletas", () => {
  assert.equal(corrigir("4BCIDZ3"), "ABC1D23");
  assert.equal(corrigir("ABC1023"), "ABC1023");
  assert.equal(corrigir("4BC"), "4BC");
});
test("métricas de placa exata, caractere, precisão e tempo", () => {
  const m = medir([
    { truth: "ABC1234", value: "ABC1234", ms: 10 },
    { truth: "ABC1234", value: "ABX", ms: 20 },
  ]);
  assert.equal(m.exatas, 1);
  assert.equal(m.acuracia, 9 / 14);
  assert.equal(m.precisao, 9 / 10);
  assert.equal(m.ms, 15);
  assert.equal(medir([]).acuracia, 0);
});
test("limiar de Otsu separa os dois tons da faixa central", () => {
  const gray = Uint8ClampedArray.from({ length: 400 }, (_, i) =>
    i % 20 < 8 ? 40 : 200,
  );
  const t = otsu(gray, 20, 20);
  assert.ok(t >= 40 && t < 200);
});
test("faixa dos caracteres, com folga e sem sair da imagem", () => {
  const caixas = [0, 20, 40, 60].map((x) => ({ x, y: 10, w: 10, h: 20 }));
  assert.deepEqual(faixa(caixas, 100, 50), { x: 0, y: 7, w: 73, h: 26 });
  assert.deepEqual(faixa(caixas.slice(1), 100, 50), {
    x: 0,
    y: 0,
    w: 100,
    h: 50,
  });
});
test("escolha automática prefere formato de placa, depois 7 posições", () => {
  const l = (value) => ({ value });
  assert.equal(escolher([l("AB"), l("ABC1234")]).value, "ABC1234");
  assert.equal(escolher([l("AB"), l("1234567")]).value, "1234567");
  assert.equal(escolher([l("AB"), l("")]).value, "AB");
});
test("as 41 anotações apontam para fotos que existem, com o texto no nome", () => {
  const fotos = lerAnotacoes(
    readFileSync(new URL("../dataset/anotacoes.csv", import.meta.url), "utf8"),
  );
  assert.equal(fotos.length, 41);
  assert.equal(fotos.filter((f) => f.tipo === "Mercosul").length, 20);
  for (const f of fotos) {
    assert.ok(valida(f.placa), f.arquivo);
    assert.ok(f.arquivo.replace("-", "").includes(f.placa), f.arquivo);
    assert.ok(f.crop.w > 0 && f.crop.h > 0);
    assert.ok(
      existsSync(new URL("../dataset/images/" + f.arquivo, import.meta.url)),
    );
  }
});
