import { defineConfig } from "vite";

const apiProxy = {
  target: process.env.API_ORIGIN || "http://127.0.0.1:8000",
  changeOrigin: false,
};

export default defineConfig({
  server: {
    strictPort: true,
    proxy: { "/api": apiProxy, "/health": apiProxy },
  },
});
