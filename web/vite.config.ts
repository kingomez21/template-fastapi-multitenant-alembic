import { defineConfig } from "vite";
import { resolve } from "path";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig(({ mode }) => ({
  root: ".",
  build: {
    outDir: "../static/dist",
    emptyOutDir: true,
    manifest: true,
    cssCodeSplit: false,
    rollupOptions: {
      input: resolve(__dirname, "src/main.ts"),
      output: {
        entryFileNames:
          mode === "production" ? "[name]-[hash].js" : "[name].js",
        assetFileNames:
          mode === "production"
            ? "assets/[name]-[hash][extname]"
            : "assets/[name][extname]",
      },
    },
  },
  plugins: [
    // Workbox solo se activa en production build
    ...(mode === "production"
      ? [
          VitePWA({
            strategies: "generateSW",
            registerType: "autoUpdate",
            workbox: {
              // Prefija todas las URLs precacheadas con /static/dist/
              // ya que el outDir no es la raíz del servidor
              modifyURLPrefix: { "": "/static/dist/" },
              globPatterns: ["**/*.{js,css,woff2,png,svg,jpg}"],
              // Excluir archivos del SW que no son assets de la app
              globIgnores: ["registerSW.js", "sw.js", "workbox-*.js", "manifest.webmanifest"],
              // Desactivar el fallback SPA: FastAPI/Jinja2 maneja el routing
              navigateFallback: null,
              clientsClaim: true,
              skipWaiting: true,
              runtimeCaching: [
                {
                  urlPattern: /\/static\/dist\/.+\.js$/,
                  handler: "CacheFirst",
                  options: {
                    cacheName: "js-cache",
                    expiration: { maxEntries: 50, maxAgeSeconds: 30 * 24 * 60 * 60 },
                  },
                },
                {
                  urlPattern: /\/static\/dist\/.+\.css$/,
                  handler: "CacheFirst",
                  options: {
                    cacheName: "css-cache",
                    expiration: { maxEntries: 20, maxAgeSeconds: 30 * 24 * 60 * 60 },
                  },
                },
              ],
            },
          }),
        ]
      : []),
  ],
}));
