import "@fontsource-variable/overpass";
import "maplibre-gl/dist/maplibre-gl.css";
import "./styles.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { setWorkerUrl } from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.jsx";

// Vite moves MapLibre's files, so tell it where its background worker ended up.
setWorkerUrl(workerUrl);

const queryClient = new QueryClient({
  // The data only changes when we load a new download, so keep what we have.
  defaultOptions: { queries: { staleTime: Infinity, retry: 1 } },
});

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
);
