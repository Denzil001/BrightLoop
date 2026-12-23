import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";

// Next writes the selected distDir into a shared generated declaration file.
// Keep the normal workspace reference stable after a benchmark build as well.
const result = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
  stdio: "inherit",
  env: process.env,
});
const declaration = new URL("../next-env.d.ts", import.meta.url);
const content = readFileSync(declaration, "utf8");
writeFileSync(declaration, content.replaceAll("./.next-benchmark/types/routes.d.ts", "./.next/types/routes.d.ts"));
process.exit(result.status ?? 1);
