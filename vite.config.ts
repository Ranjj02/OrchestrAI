import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

// `vite build` writes to dist/spa, which FastAPI (app/main.py) serves.
// `vite` (dev mode, hot reload) forwards /api to the running FastAPI server.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 8080,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: "dist/spa",
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./client"),
    },
  },
});
