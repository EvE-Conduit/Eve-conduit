// Renders a page with a front end's Markdown component and prints the HTML, for test_markdown.py.
//   node render_markdown.mjs <frontend folder with node_modules> <markdown.tsx> <site origin> <markdown text>
// The .tsx is compiled with the site's own Vite (oxc) into a temporary folder; nothing in the repository is written.
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [frontend, file, origin, text] = process.argv.slice(2);
const require = createRequire(join(resolve(frontend), "package.json"));
const url = (name) => pathToFileURL(require.resolve(name)).href;

const { transformWithOxc } = await import(url("vite"));
const { code } = await transformWithOxc(readFileSync(file, "utf8"), file, { lang: "tsx", jsx: { runtime: "automatic" } });
const linked = code.replace(/from\s+"([^".][^"]*)"/g, (_, name) => `from "${url(name)}"`);

const dir = mkdtempSync(join(process.env.TMPDIR || tmpdir(), "conduit-md-"));
try {
  const out = join(dir, "markdown.mjs");
  writeFileSync(out, linked);
  globalThis.window = { location: { origin } };
  const { Markdown } = await import(pathToFileURL(out).href);
  const { createElement } = require("react");
  const { renderToStaticMarkup } = require("react-dom/server");
  const { MemoryRouter } = await import(url("react-router"));
  process.stdout.write(renderToStaticMarkup(createElement(MemoryRouter, null, createElement(Markdown, { text, linkBase: "/p/wiki" }))));
} finally {
  rmSync(dir, { recursive: true, force: true });
}
