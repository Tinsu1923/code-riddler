import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// /api requests go to Django on port 8000 during development, so the browser
// never needs CORS. Open the app at http://localhost:5173 (an authorised Firebase domain).
export default defineConfig({
  plugins: [react()],
  server: {
    host: "localhost",
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.js",
  },
});
