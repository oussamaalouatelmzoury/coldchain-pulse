import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const target = process.env.VITE_API_TARGET ?? "http://localhost:8000";

export default defineConfig({
  // GitHub Pages serves the app from /coldchain-pulse/
  base: process.env.VITE_BASE ?? "/",
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target, ws: true, changeOrigin: true, rewrite: (p) => p.replace(/^\/api/, "") },
    },
  },
});
