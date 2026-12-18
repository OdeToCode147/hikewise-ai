import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5180,
    // Windows folders shared with Docker do not report file changes.
    watch: { usePolling: true },
    proxy: {
      "/photos": {
        target: process.env.API_URL ?? "http://localhost:8010",
        changeOrigin: false,
      },
      "/api": {
        target: process.env.API_URL ?? "http://localhost:8010",
        // Keep "localhost" as the host name, which Django already allows.
        changeOrigin: false,
      },
    },
  },
});
