import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Dev server on :5173, API calls proxied to Django on :8000.
// v55 speed: vendor split (long-cacheable), esbuild minify, no sourcemaps.
export default defineConfig({
  plugins: [react()],
  build: {
    target: "es2018",
    minify: "esbuild",
    cssMinify: "esbuild",
    sourcemap: false,
    assetsInlineLimit: 4096,
    chunkSizeWarningLimit: 600,
    rollupOptions: { output: { manualChunks: {
      react: ["react", "react-dom", "react-router-dom"],
      axios: ["axios"],
    } } },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/media": "http://127.0.0.1:8000",
      "/ws": { target: "http://127.0.0.1:8000", ws: true },
    },
  },
});
