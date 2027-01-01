// Copies the design from ../design into the frontend, so that there is only one
// place to change it. Runs by itself before "dev", "build" and "check".
//   design/tokens.css, components.css, fonts/  ->  generated/design/
//   design/pictures/                           ->  public/pictures/
//   design/icons/*.svg                         ->  generated/icons.ts
// Git ignores the copies. Never edit them.
import { cp, mkdir, readdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import path from "node:path";

const here = path.resolve(import.meta.dirname, "..");
const design = path.resolve(here, "../design");
const generated = path.join(here, "generated");

for (const needed of ["tokens.css", "components.css", "icons", "pictures/note.webp", "fonts/outfit-latin.woff2"]) {
  await stat(path.join(design, needed)).catch(() => {
    console.error(`\ndesign/${needed} is missing. The frontend needs the design/ folder next to it.\n`);
    process.exit(1);
  });
}

await rm(generated, { recursive: true, force: true });
await mkdir(path.join(generated, "design"), { recursive: true });
for (const name of ["tokens.css", "components.css", "fonts"]) {
  await cp(path.join(design, name), path.join(generated, "design", name), { recursive: true });
}
await cp(path.join(design, "pictures"), path.join(here, "public/pictures"), { recursive: true });

const icons = {};
for (const file of (await readdir(path.join(design, "icons"))).sort()) {
  const drawing = (await readFile(path.join(design, "icons", file), "utf8")).match(/<path d="([^"]+)"/);
  if (file.endsWith(".svg") && drawing) icons[file.slice(0, -4)] = drawing[1];
}
await writeFile(
  path.join(generated, "icons.ts"),
  `// Made by scripts/copy-design.mjs from design/icons. Do not edit.\nexport const icons = ${JSON.stringify(icons, null, 2)} as const;\n`,
);
console.log(`Design copied: ${Object.keys(icons).length} icons.`);
