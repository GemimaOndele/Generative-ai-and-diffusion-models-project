import { defineConfig } from "vite";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  root: here,
  publicDir: false,
  build: {
    outDir: resolve(here, "../dist"),
    emptyOutDir: true,
    cssCodeSplit: false,
    sourcemap: false,
    rollupOptions: {
      input: resolve(here, "main.jsx"),
      output: {
        entryFileNames: "app.mjs",
        assetFileNames: "app.css",
        chunkFileNames: "chunks/[name].mjs"
      }
    }
  }
});
