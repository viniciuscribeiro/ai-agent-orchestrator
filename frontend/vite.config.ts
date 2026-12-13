import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5101,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8101",
        rewrite: (p) => p.replace(/^\/api/, ""),
        ws: true,
      },
    },
  },
});
