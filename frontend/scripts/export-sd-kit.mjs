import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(frontendRoot, "..");
// The UI package is installed under the npm alias "house-ui" (see package.json).
const pkgRoot = path.join(frontendRoot, "node_modules", "house-ui");
const pkgDist = path.join(pkgRoot, "dist");
const outDir = path.join(repoRoot, "docs", "sd-kit");

if (!fs.existsSync(pkgDist)) {
  throw new Error(`Missing installed house-ui/dist at ${pkgDist}`);
}

fs.rmSync(outDir, { recursive: true, force: true });
fs.mkdirSync(outDir, { recursive: true });

// Read each file's place from the package's own exports map, and save the main stylesheet as house-kit.css.
const exportsMap = JSON.parse(fs.readFileSync(path.join(pkgRoot, "package.json"), "utf8")).exports || {};
for (const [entry, file] of [["./tokens.css", "tokens.css"], ["./style.css", "house-kit.css"], ["./fonts.css", "fonts.css"]]) {
  const rel = typeof exportsMap[entry] === "string" ? exportsMap[entry] : null;
  if (!rel) {
    throw new Error(`The UI package does not export ${entry}`);
  }
  const src = path.join(pkgRoot, rel);
  const dst = path.join(outDir, file);
  if (!fs.existsSync(src)) {
    throw new Error(`Missing dist file: ${src}`);
  }
  fs.copyFileSync(src, dst);
}

for (const dir of ["fonts", "icons"]) {
  const srcDir = path.join(pkgDist, dir);
  const dstDir = path.join(outDir, dir);
  if (fs.existsSync(srcDir)) {
    fs.cpSync(srcDir, dstDir, { recursive: true });
  }
}

console.log(`[export-sd-kit] Exported house-ui assets -> ${outDir}`);
