import { useEffect, useMemo, useRef, useState } from "react";

import { colourBy, FIRE_AGES, fireAge } from "../fireAge.js";
import {
  Layer,
  Map,
  MAP_SETTINGS,
  NavigationControl,
  Popup,
  Source,
} from "../mapLibrary.js";

const VICTORIA = [
  [140.9, -39.2],
  [150.0, -33.9],
];
const EMPTY = { type: "FeatureCollection", features: [] };
const ROUND = { "line-cap": "round", "line-join": "round" };
// Purple, because the fire colours and the unburnt blue are already taken.
const PHOTO = "#6d28d9";
const NO_PHOTOS = [];
const CLICKABLE = ["photos", "trail-starts", "track-touch-area"];

function collection(features) {
  return { type: "FeatureCollection", features };
}

/** The smallest box around a walk: [[west, south], [east, north]]. */
function boundsOf(multiLine) {
  const points = multiLine.coordinates.flat();
  const longitudes = points.map(([longitude]) => longitude);
  const latitudes = points.map(([, latitude]) => latitude);
  return [
    [Math.min(...longitudes), Math.min(...latitudes)],
    [Math.max(...longitudes), Math.max(...latitudes)],
  ];
}

export default function TrailMap({
  trails,
  sections = EMPTY,
  selectedTrail,
  trailFires,
  allFires = EMPTY,
  photos = NO_PHOTOS,
  onOpenPhoto,
  selectedFireId,
  fireAgeId,
  showFires,
  onShowFires,
  onSelectTrail,
}) {
  const mapRef = useRef(null);
  const [loaded, setLoaded] = useState(false);
  const [hovered, setHovered] = useState(null);
  // On a phone the colour key would cover the map, so it starts closed.
  const [startsOpen] = useState(() => window.innerWidth > 800);

  const selectedId = selectedTrail?.properties.id;
  const selectedFire = trailFires.find((fire) => fire.id === selectedFireId);

  const starts = useMemo(
    () =>
      collection(
        trails.map(({ properties }) => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: properties.start },
          properties,
        })),
      ),
    [trails],
  );

  // Photos of plants that may be rare have no location, so they are never here.
  const photoPoints = useMemo(
    () =>
      collection(
        photos
          .filter((photo) => photo.location)
          .map((photo) => ({
            type: "Feature",
            geometry: { type: "Point", coordinates: photo.location },
            properties: { photo: photo.id },
          })),
      ),
    [photos],
  );

  const tracks = useMemo(() => {
    const shown = new Set(trails.map((trail) => trail.properties.id));
    if (selectedId) shown.add(selectedId);
    return collection(
      sections.features
        .filter((section) => shown.has(section.properties.id))
        // The chosen walk last, so it is drawn on top.
        .sort(
          (a, b) =>
            (a.properties.id === selectedId) - (b.properties.id === selectedId),
        ),
    );
  }, [sections, trails, selectedId]);

  const fireAreas = useMemo(() => {
    if (selectedFire) return collection([fireFeature(selectedFire, "area")]);
    if (!showFires) return EMPTY;
    // Oldest first, so the newest is drawn on top.
    if (selectedId) {
      return collection(
        trailFires.map((fire) => fireFeature(fire, "area")).reverse(),
      );
    }
    if (!fireAgeId) return allFires;
    return collection(
      allFires.features.filter(
        (fire) => fireAge(fire.properties.season).id === fireAgeId,
      ),
    );
  }, [selectedFire, showFires, selectedId, trailFires, allFires, fireAgeId]);

  useEffect(() => {
    if (!loaded) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    mapRef.current.fitBounds(
      selectedTrail ? boundsOf(selectedTrail.geometry) : VICTORIA,
      { padding: selectedTrail ? 70 : 20, maxZoom: 15, duration: calm ? 0 : 900 },
    );
  }, [loaded, selectedTrail]);

  // While one fire is chosen, the rest of that walk turns grey.
  const trackColour = selectedFire
    ? ["case", ["==", ["get", "id"], selectedId], "#78716c", colourBy("last_burnt")]
    : colourBy("last_burnt");

  return (
    <div className="map">
      <Map
        {...MAP_SETTINGS}
        ref={mapRef}
        initialViewState={{ bounds: VICTORIA, fitBoundsOptions: { padding: 20 } }}
        interactiveLayerIds={loaded ? CLICKABLE : []}
        cursor={hovered ? "pointer" : "grab"}
        onMouseMove={({ features, lngLat }) => {
          if (features?.[0]?.properties.photo) {
            setHovered({ lngLat });
            return;
          }
          const id = features?.[0]?.properties.id;
          const trail = id && trails.find(({ properties }) => properties.id === id);
          setHovered(trail ? { trail: trail.properties, lngLat } : null);
        }}
        onMouseOut={() => setHovered(null)}
        onClick={({ features }) => {
          const { photo, id } = features?.[0]?.properties ?? {};
          if (photo) onOpenPhoto(photo);
          if (!id) return;
          setHovered(null); // the map moves away from under the label
          onSelectTrail(id);
        }}
        onLoad={() => setLoaded(true)}
      >
        <NavigationControl position="top-right" showCompass={false} />

        <Source id="fire-areas" type="geojson" data={fireAreas}>
          <Layer
            id="fire-areas"
            type="fill"
            paint={{
              "fill-color": colourBy("season"),
              "fill-opacity": selectedId ? 0.22 : 0.35,
            }}
          />
          <Layer
            id="fire-edges"
            type="line"
            paint={{
              "line-color": colourBy("season"),
              "line-width": selectedId ? 1.5 : 0.5,
            }}
          />
        </Source>

        <Source id="tracks" type="geojson" data={tracks}>
          <Layer
            id="track-outlines"
            type="line"
            minzoom={8}
            layout={ROUND}
            paint={{
              "line-color": "#ffffff",
              "line-width": ["case", ["==", ["get", "id"], selectedId ?? ""], 9, 5],
            }}
          />
          <Layer
            id="tracks"
            type="line"
            minzoom={8}
            layout={ROUND}
            paint={{
              "line-color": trackColour,
              "line-width": ["case", ["==", ["get", "id"], selectedId ?? ""], 5, 3],
            }}
          />
          {/* Thin lines are hard to hit, so this wide invisible one takes clicks. */}
          <Layer
            id="track-touch-area"
            type="line"
            minzoom={8}
            paint={{ "line-color": "#ffffff", "line-width": 18, "line-opacity": 0 }}
          />
        </Source>

        <Source
          id="burnt-track"
          type="geojson"
          data={
            selectedFire
              ? collection([fireFeature(selectedFire, "burnt_track")])
              : EMPTY
          }
        >
          <Layer
            id="burnt-track"
            type="line"
            layout={ROUND}
            paint={{ "line-color": colourBy("season"), "line-width": 6 }}
          />
        </Source>

        <Source id="trail-starts" type="geojson" data={starts}>
          <Layer
            id="trail-starts"
            type="circle"
            paint={{
              "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 5, 12, 7],
              "circle-color": colourBy("last_fire"),
              "circle-stroke-color": "#ffffff",
              "circle-stroke-width": 1.5,
            }}
          />
        </Source>

        <Source id="photos" type="geojson" data={photoPoints}>
          <Layer
            id="photos"
            type="circle"
            paint={{
              "circle-radius": 8,
              "circle-color": PHOTO,
              "circle-stroke-color": "#ffffff",
              "circle-stroke-width": 3,
            }}
          />
        </Source>

        {hovered && (
          <Popup
            longitude={hovered.lngLat.lng}
            latitude={hovered.lngLat.lat}
            closeButton={false}
            closeOnClick={false}
            offset={14}
          >
            {hovered.trail ? (
              <>
                <strong>{hovered.trail.name}</strong>
                <br />
                {hovered.trail.last_fire
                  ? `Last recorded fire: ${hovered.trail.last_fire}`
                  : "No recorded fire"}
              </>
            ) : (
              "Community photo"
            )}
          </Popup>
        )}
      </Map>

      <details className="legend" open={startsOpen}>
        <summary>{selectedId ? "Track last burnt" : "Last recorded fire"}</summary>
        <ul>
          {FIRE_AGES.map((age) => (
            <li key={age.id}>
              <span className="dot" style={{ background: age.colour }} />
              {age.label}
            </li>
          ))}
          {photoPoints.features.length > 0 && (
            <li>
              <span className="dot" style={{ background: PHOTO }} />
              Community photo
            </li>
          )}
        </ul>
        <label>
          <input
            type="checkbox"
            checked={showFires}
            onChange={(event) => onShowFires(event.target.checked)}
          />
          Show fire areas
        </label>
        {showFires && !selectedId && <p className="small">Fires near these walks only</p>}
      </details>
    </div>
  );
}

function fireFeature(fire, shape) {
  return {
    type: "Feature",
    geometry: fire[shape],
    properties: { season: fire.season },
  };
}
