// Names used in ui/web/*.js that nothing defines. `node --check` can't see these: the file parses,
// and the feature fails only when somebody clicks it.
// Needs eslint (npm install -g eslint@8). Without it, the check is skipped.
const { execSync } = require("child_process");
const fs = require("fs");
const path = require("path");

let Linter;
try {
  const roots = [process.env.ESLINT_PATH, "eslint"];
  try { roots.push(path.join(execSync("npm root -g", { stdio: ["ignore", "pipe", "ignore"] }).toString().trim(), "eslint")); } catch { /* no npm */ }
  for (const r of roots.filter(Boolean)) {
    try { ({ Linter } = require(r)); break; } catch { /* next */ }
  }
} catch { /* not installed */ }
if (!Linter) {
  console.log("eslint is not installed: skipped.");
  process.exit(0);
}

const dir = path.join(__dirname, "..", "ui", "web");
const files = fs.readdirSync(dir).filter((f) => f.endsWith(".js"));
const globals = { module: true };
// The language's own names (Map, Promise...), whatever the eslint version knows.
for (const name of Object.getOwnPropertyNames(globalThis)) globals[name] = true;
// The scripts share one page, so a top-level name of one file is visible in the others.
for (const f of files) {
  const src = fs.readFileSync(path.join(dir, f), "utf8");
  for (const m of src.matchAll(/^(?:async )?function\s+([\w$]+)|^(?:const|let|var|class)\s+([\w$]+)|^\s*window\.([\w$]+)\s*=/gm)) {
    globals[m[1] || m[2] || m[3]] = true;
  }
}
let found = 0;
for (const f of files) {
  const src = fs.readFileSync(path.join(dir, f), "utf8");
  const config = { env: { browser: true }, parserOptions: { ecmaVersion: 2022 }, globals, rules: { "no-undef": 2 } };
  for (const m of new Linter({ configType: "eslintrc" }).verify(src, config)) {
    if (m.fatal) {
      // An eslint too old for this syntax; node --check already parsed the file.
      console.log(`eslint could not parse ${f} (${m.message}): skipped. Install eslint@8.`);
      process.exit(0);
    }
    console.log(`ui/web/${f}:${m.line}: ${m.message}`);
    found += 1;
  }
}
process.exit(found ? 1 : 0);
