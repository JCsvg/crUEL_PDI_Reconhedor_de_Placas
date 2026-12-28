import { build } from "esbuild";
import { cp, copyFile, rm } from "node:fs/promises";
await rm("dist", { recursive: true, force: true });
await cp("public", "dist", { recursive: true });
// as fotos do projeto saem do dataset na hora do build, sem cópia no git
await cp("../dataset/images", "dist/fotos", { recursive: true });
for (const [from, to] of [
  ["tesseract.js/dist/worker.min.js", "worker.min.js"],
  ["tesseract.js/dist/worker.min.js.LICENSE.txt", "worker.min.js.LICENSE.txt"],
  ["tesseract.js-core/LICENSE", "LICENSE-ocr.txt"],
  ["tesseract.js/LICENSE.md", "LICENSE-tesseract.md"],
  [
    "@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz",
    "eng.traineddata.gz",
  ],
  ...["", "-simd"].map((v) => [
    "tesseract.js-core/tesseract-core" + v + "-lstm.wasm.js",
    "tesseract-core" + v + "-lstm.wasm.js",
  ]),
  ...[400, 600, 700].map((weight) => {
    const file = "source-sans-3-latin-" + weight + "-normal.woff2";
    return ["@fontsource/source-sans-3/files/" + file, file];
  }),
  ["@fontsource/source-sans-3/LICENSE", "LICENSE-source-sans.txt"],
])
  await copyFile("node_modules/" + from, "dist/" + to);
await build({
  entryPoints: ["app.mjs"],
  bundle: true,
  outfile: "dist/app.js",
  minify: true,
  loader: { ".csv": "text" },
  legalComments: "eof",
});
