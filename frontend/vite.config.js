import { defineConfig } from "vite";

// React JSX is compiled by Vite's built-in esbuild (each .jsx file imports React).
// /api requests go to Django on port 8000 during development, so the browser
// never needs CORS. Open the app at http://localhost:5173 (an authorised Firebase domain).
export default defineConfig({
  esbuild: { jsx: "automatic" },
  server: {
    host: "localhost",
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
