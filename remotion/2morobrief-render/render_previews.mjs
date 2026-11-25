import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { bundle } from "@remotion/bundler";
import { openBrowser, selectComposition, renderStill } from "@remotion/renderer";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function main() {
  const args = process.argv.slice(2);
  let targetsPath = null;
  let briefPath = null;

  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--targets" && args[i + 1]) {
      targetsPath = path.resolve(args[i + 1]);
      i++;
    } else if (args[i] === "--brief" && args[i + 1]) {
      briefPath = path.resolve(args[i + 1]);
      i++;
    }
  }

  if (!targetsPath || !fs.existsSync(targetsPath)) {
    console.error("Missing or invalid --targets file argument");
    process.exit(1);
  }

  const rawTargets = JSON.parse(fs.readFileSync(targetsPath, "utf-8"));
  const targets = Array.isArray(rawTargets) ? rawTargets : [rawTargets];
  let briefData = {};
  if (briefPath && fs.existsSync(briefPath)) {
    try {
      briefData = JSON.parse(fs.readFileSync(briefPath, "utf-8"));
    } catch (e) {
      console.warn("Could not parse brief JSON, continuing with default props", e);
    }
  }

  const startTime = Date.now();
  console.log(`[render_previews] Bundling composition for ${targets.length} stills...`);
  const bundleLocation = await bundle({
    entryPoint: path.resolve(__dirname, "src/index.ts"),
    onProgress: () => {},
  });

  console.log("[render_previews] Opening Chromium instance...");
  const browser = await openBrowser("chrome");

  try {
    const composition = await selectComposition({
      serveUrl: bundleLocation,
      id: "2moroBrief",
      inputProps: briefData,
      browser,
    });

    console.log(`[render_previews] Rendering ${targets.length} frames...`);
    // Stills are independent; render a few at a time on the shared browser.
    const BATCH = 4;
    for (let i = 0; i < targets.length; i += BATCH) {
      await Promise.all(targets.slice(i, i + BATCH).map((item) => {
        fs.mkdirSync(path.dirname(item.path), { recursive: true });
        return renderStill({
          composition,
          serveUrl: bundleLocation,
          frame: item.frame,
          output: item.path,
          inputProps: briefData,
          browser,
          overwrite: true,
        });
      }));
    }

    const elapsed = ((Date.now() - startTime) / 1000).toFixed(2);
    console.log(`[render_previews] Finished ${targets.length} preview stills in ${elapsed}s`);
  } finally {
    if (browser) {
      await browser.close({ silent: false });
    }
    // bundle() leaves a full public-dir copy (~300 MB) in %TEMP% on every run.
    fs.rmSync(bundleLocation, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error("[render_previews] Error:", err);
  process.exit(1);
});
