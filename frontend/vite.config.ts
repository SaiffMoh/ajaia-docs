import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5280,
    strictPort: true,
    proxy: { "/api": { target: "http://localhost:8200", changeOrigin: true } },
  },
  build: { outDir: "dist" },
});
