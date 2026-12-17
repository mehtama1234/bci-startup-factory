import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(frontendRoot, "..");
const pkgDist = path.join(frontendRoot, "node_modules", "@mehtama1234", "signal-desk-ui", "dist");
const outDir = path.join(repoRoot, "docs", "sd-kit");

if (!fs.existsSync(pkgDist)) {
  throw new Error(`Missing installed @mehtama1234/signal-desk-ui/dist at ${pkgDist}`);
}

fs.rmSync(outDir, { recursive: true, force: true });
fs.mkdirSync(outDir, { recursive: true });

for (const file of ["tokens.css", "signal-desk-ui.css", "fonts.css"]) {
  const src = path.join(pkgDist, file);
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

console.log(`[export-sd-kit] Exported @mehtama1234/signal-desk-ui assets -> ${outDir}`);
