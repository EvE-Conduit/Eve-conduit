import { createHash } from "node:crypto";
import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

import { sharedModules } from "./vite-shared-modules.ts";

const backend = process.env.CONDUIT_BACKEND ?? "http://127.0.0.1:8000";
const proxy = Object.fromEntries(["/api", "/sso", "/static", "/django-admin"].map((p) => [p, backend]));

/**
 * A Content-Security-Policy <meta> with script-src for the built index.html: scripts only from this site (the app,
 * /sdk/ and the plugin bundles under /static/) plus the page's own inline scripts (the theme script and the import
 * map), pinned by their hashes. Any other inline script or event handler is refused, so a slip that lets HTML into
 * the page can't run code. connect-src 'self': the app only ever calls its own API, so a script that did get in
 * couldn't send what it reads anywhere else that way. The web server's header sets the rest (frame-ancestors etc.);
 * a meta tag can't. Only for builds: the dev server injects its own inline scripts.
 * No img-src: admins may use a logo or landing image from any https:// address, and Discord avatars come from its CDN.
 */
export function inlineScriptCsp(): Plugin {
  return {
    name: "conduit-inline-script-csp",
    apply: "build",
    transformIndexHtml: {
      order: "post",
      handler(html) {
        const hashes = [...html.matchAll(/<script\b(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi)].map(
          (m) => `'sha256-${createHash("sha256").update(m[1]!, "utf8").digest("base64")}'`,
        );
        const policy = ["script-src 'self'", ...hashes].join(" ") + "; connect-src 'self'; object-src 'none'; base-uri 'self'";
        return [{ tag: "meta", attrs: { "http-equiv": "Content-Security-Policy", content: policy }, injectTo: "head-prepend" }];
      },
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), sharedModules(), inlineScriptCsp()],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: { port: 5173, proxy },
  preview: { port: 4173, proxy },
  build: {
    target: "es2022",
    chunkSizeWarningLimit: 900,
  },
});
