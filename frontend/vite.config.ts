import { defineConfig } from "vite";

const apiProxy = {
  target: process.env.API_ORIGIN || "http://127.0.0.1:8000",
  changeOrigin: false,
};

export default defineConfig({
  plugins: [{
    name: "exclude-development-login",
    apply: "build",
    generateBundle(_, bundle) {
      for (const asset of Object.values(bundle)) {
        if (asset.type === "chunk" && /dev-accounts|Cuenta de prueba local/.test(asset.code)) {
          this.error("La compilación de producción contiene el acceso de desarrollo.");
        }
      }
    },
  }],
  server: {
    strictPort: true,
    proxy: { "/api": apiProxy, "/health": apiProxy },
  },
});
