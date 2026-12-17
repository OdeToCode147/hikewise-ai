import { LngLatBounds } from "maplibre-gl";
import { useEffect, useMemo, useRef, useState } from "react";
import Map, { Layer, NavigationControl, Source } from "react-map-gl/maplibre";

import { fireName } from "../format.js";

const VICTORIA = [
  [140.9, -39.2],
  [150.0, -33.9],
];

// Map layers cannot read CSS variables. Keep these in step with styles.css.
const GREEN = "#065f46";
const BUSHFIRE = "#c2410c";
const BURN = "#6d4aa8";
const UNKNOWN = "#57534e";
const FIRE_COLOUR = [
  "match",
  ["get", "type"],
  "bushfire",
  BUSHFIRE,
  "burn",
  BURN,
  UNKNOWN,
];

const BASE_MAP = {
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
      // Softer colours, so the walk and the fires stand out.
      paint: { "raster-saturation": -0.7, "raster-opacity": 0.75 },
    },
  ],
};

const EMPTY = { type: "FeatureCollection", features: [] };

function collection(features) {
  return { type: "FeatureCollection", features };
}

function boundsOf(multiLine) {
  return multiLine.coordinates
    .flat()
    .reduce((bounds, point) => bounds.extend(point), new LngLatBounds());
}

export default function TrailMap({
  trails = EMPTY,
  selectedTrail,
  fires,
  selectedFireId,
  onSelectTrail,
}) {
  const mapRef = useRef(null);
  const [loaded, setLoaded] = useState(false);
  const [hovering, setHovering] = useState(false);

  const starts = useMemo(
    () =>
      collection(
        trails.features.map(({ properties }) => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: properties.start },
          properties,
        })),
      ),
    [trails],
  );

  const shownFires = selectedFireId
    ? fires.filter((fire) => fire.id === selectedFireId)
    : fires;
  const toFeature = (fire, geometry) => ({
    type: "Feature",
    geometry,
    properties: { type: fire.type, name: fireName(fire) },
  });

  useEffect(() => {
    if (!loaded) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    mapRef.current.fitBounds(
      selectedTrail ? boundsOf(selectedTrail.geometry) : VICTORIA,
      { padding: selectedTrail ? 70 : 20, maxZoom: 15, duration: calm ? 0 : 900 },
    );
  }, [loaded, selectedTrail]);

  return (
    <div className="map">
      <Map
        ref={mapRef}
        initialViewState={{ bounds: VICTORIA, fitBoundsOptions: { padding: 20 } }}
        mapStyle={BASE_MAP}
        interactiveLayerIds={["trail-starts", "trail-lines"]}
        cursor={hovering ? "pointer" : "grab"}
        onMouseEnter={() => setHovering(true)}
        onMouseLeave={() => setHovering(false)}
        onClick={(event) => {
          const id = event.features?.[0]?.properties.id;
          if (id) onSelectTrail(id);
        }}
        onLoad={() => setLoaded(true)}
      >
        <NavigationControl position="top-right" showCompass={false} />

        <Source
          id="fire-areas"
          type="geojson"
          data={collection(shownFires.map((fire) => toFeature(fire, fire.area)))}
        >
          <Layer
            id="fire-areas"
            type="fill"
            paint={{
              "fill-color": FIRE_COLOUR,
              "fill-opacity": selectedFireId ? 0.3 : 0.14,
            }}
          />
          <Layer
            id="fire-edges"
            type="line"
            paint={{ "line-color": FIRE_COLOUR, "line-width": 1.5 }}
          />
        </Source>

        <Source id="trail-lines" type="geojson" data={trails}>
          <Layer
            id="trail-lines"
            type="line"
            minzoom={9}
            paint={{ "line-color": GREEN, "line-width": 3, "line-opacity": 0.6 }}
          />
        </Source>

        <Source
          id="selected-trail"
          type="geojson"
          data={selectedTrail ?? EMPTY}
        >
          <Layer
            id="selected-trail-outline"
            type="line"
            layout={{ "line-cap": "round", "line-join": "round" }}
            paint={{ "line-color": "#ffffff", "line-width": 9 }}
          />
          <Layer
            id="selected-trail"
            type="line"
            layout={{ "line-cap": "round", "line-join": "round" }}
            paint={{ "line-color": GREEN, "line-width": 5 }}
          />
        </Source>

        <Source
          id="burnt-track"
          type="geojson"
          data={collection(
            selectedFireId
              ? shownFires.map((fire) => toFeature(fire, fire.burnt_track))
              : [],
          )}
        >
          <Layer
            id="burnt-track"
            type="line"
            layout={{ "line-cap": "round", "line-join": "round" }}
            paint={{ "line-color": FIRE_COLOUR, "line-width": 5 }}
          />
        </Source>

        <Source id="trail-starts" type="geojson" data={starts}>
          <Layer
            id="trail-starts"
            type="circle"
            paint={{
              "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 4, 12, 7],
              "circle-color": GREEN,
              "circle-stroke-color": "#ffffff",
              "circle-stroke-width": 1.5,
            }}
          />
        </Source>
      </Map>

      {fires.length > 0 && (
        <ul className="legend">
          <li className="bushfire">Bushfire</li>
          <li className="burn">Planned burn</li>
          {fires.some((fire) => fire.type === "unknown") && (
            <li className="unknown">Type not recorded</li>
          )}
        </ul>
      )}
    </div>
  );
}
