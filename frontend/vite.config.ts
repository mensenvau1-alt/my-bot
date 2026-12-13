import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const backend = process.env.VITE_PROXY_TARGET || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 3000,
    proxy: {
      "/api": { target: backend, changeOrigin: true },
      "/uploads": { target: backend, changeOrigin: true },
      // Optional: open the admin dashboard on the same dev origin at /admin/
      "/admin": { target: "http://localhost:3001", changeOrigin: true, ws: true },
    },
  },
  preview: { host: "0.0.0.0", port: 3000 },
});
