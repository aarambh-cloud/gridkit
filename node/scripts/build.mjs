import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");
const distDir = path.join(root, "dist");

const tscBin = process.env.TSC_BIN || (
  fs.existsSync(path.join(root, "node_modules", ".bin", process.platform === "win32" ? "tsc.cmd" : "tsc"))
    ? path.join(root, "node_modules", ".bin", process.platform === "win32" ? "tsc.cmd" : "tsc")
    : "tsc"
);

fs.rmSync(distDir, { recursive: true, force: true });

function runTsc(tsconfig) {
  console.log(`Building ${tsconfig} with ${tscBin}...`);
  execFileSync(tscBin, ["-p", path.join(root, tsconfig)], {
    cwd: root,
    stdio: "inherit",
    shell: process.platform === "win32" && tscBin.toLowerCase().endsWith(".cmd"),
  });
}

runTsc("tsconfig.cjs.json");
runTsc("tsconfig.esm.json");

fs.writeFileSync(path.join(distDir, "cjs", "package.json"), JSON.stringify({ type: "commonjs" }, null, 2) + "\n");
fs.writeFileSync(path.join(distDir, "esm", "package.json"), JSON.stringify({ type: "module" }, null, 2) + "\n");
console.log("Build complete: dist/cjs + dist/esm");
