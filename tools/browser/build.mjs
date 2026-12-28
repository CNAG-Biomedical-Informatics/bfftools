// Pin and bundle third-party assets here, never during an end user's installation.
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

process.chdir(fileURLToPath(new URL(".", import.meta.url)));
const assets = "../../src/bff_tools/browser_assets/";
const vendor = assets + "vendor/";
const read = (file) => fs.readFileSync(file, "utf8");

await build({
  stdin: {
    contents: [
      'export {default as SQLiteFactory} from "wa-sqlite/dist/wa-sqlite.mjs";',
      'export * as SQLite from "wa-sqlite";',
      'export * as VFS from "wa-sqlite/src/VFS.js";',
      'export {default as wasm} from "wa-sqlite/dist/wa-sqlite.wasm";',
    ].join("\n"),
    resolveDir: process.cwd(),
  },
  bundle: true,
  platform: "browser",
  target: "es2020", // Include a decoder on browsers without Uint8Array.fromBase64.
  format: "iife",
  globalName: "waSqlite",
  define: { "import.meta.url": JSON.stringify("file:///bfftools/") },
  minify: true,
  loader: { ".wasm": "binary" },
  outfile: vendor + "wa-sqlite.min.js",
});

const source = read(assets + "report.html") + read(assets + "report.js");
const icons = new Set(Array.from(source.matchAll(/\[\[([a-z0-9-]+)\]\]/g), (m) => m[1]));
const symbols = Array.from(icons)
  .sort()
  .map((name) => {
    const svg = read("node_modules/lucide-static/icons/" + name + ".svg");
    const paths = svg.split(/<svg[^>]*>/)[1].split("</svg>")[0];
    return '<symbol id="icon-' + name + '" viewBox="0 0 24 24">' + paths + "</symbol>";
  });
fs.writeFileSync(vendor + "lucide.svg", symbols.join("\n") + "\n");
const licenses = ["wa-sqlite", "lucide-static"].map(
  (name) => name + "\n" + read("node_modules/" + name + "/LICENSE").trim(),
);
fs.writeFileSync(vendor + "NOTICE.txt", licenses.join("\n\n") + "\n");
fs.copyFileSync("../../docs-site/static/img/bfftools-mark.png", assets + "mark.png");
