/*
 * Mapbox when there is a token in .env, otherwise MapLibre with OpenStreetMap.
 * This way the project still runs for anyone who clones it without an account.
 * Both libraries share the same React components, and only one is downloaded.
 */
const token = import.meta.env.VITE_MAPBOX_TOKEN;

const OPENSTREETMAP = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      maxzoom: 19,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    },
  },
  layers: [
    {
      id: "osm",
      type: "raster",
      source: "osm",
      // Softer colours, so the walks and the fires stand out.
      paint: { "raster-saturation": -0.7, "raster-opacity": 0.75 },
    },
  ],
};

async function loadMapbox() {
  await import("mapbox-gl/dist/mapbox-gl.css");
  return import("react-map-gl/mapbox");
}

async function loadMapLibre() {
  const [library, { setWorkerUrl }, worker] = await Promise.all([
    import("react-map-gl/maplibre"),
    import("maplibre-gl"),
    import("maplibre-gl/dist/maplibre-gl-worker.mjs?url"),
    import("maplibre-gl/dist/maplibre-gl.css"),
  ]);
  // Vite moves MapLibre's files, so tell it where its background worker ended up.
  setWorkerUrl(worker.default);
  return library;
}

export const {
  default: Map,
  Layer,
  Marker,
  NavigationControl,
  Popup,
  Source,
} = await (token ? loadMapbox() : loadMapLibre());

export const MAP_SETTINGS = token
  ? { mapboxAccessToken: token, mapStyle: "mapbox://styles/mapbox/outdoors-v12" }
  : { mapStyle: OPENSTREETMAP };
