import { build } from "esbuild";
import { cp, copyFile } from "node:fs/promises";
await cp("public", "dist", { recursive: true });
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
  ...[
    ["overpass", 400],
    ["overpass", 700],
    ["overpass", 900],
    ["overpass-mono", 700],
  ].map(([family, weight]) => {
    const file = family + "-latin-" + weight + "-normal.woff2";
    return ["@fontsource/" + family + "/files/" + file, file];
  }),
  ["@fontsource/overpass/LICENSE", "LICENSE-overpass.txt"],
])
  await copyFile("node_modules/" + from, "dist/" + to);
await build({
  entryPoints: ["app.mjs"],
  bundle: true,
  outfile: "dist/app.js",
  minify: true,
  legalComments: "eof",
});
