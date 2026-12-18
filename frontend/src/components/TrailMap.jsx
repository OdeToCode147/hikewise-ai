import { useEffect, useMemo, useRef, useState } from "react";

import { colourBy, FIRE_AGES, fireAge } from "../fireAge.js";
import {
  Layer,
  Map,
  MAP_SETTINGS,
  Marker,
  NavigationControl,
  Popup,
  Source,
} from "../mapLibrary.js";
import { fireTypeLabel, photoTitle } from "../format.js";
import CameraIcon from "./CameraIcon.jsx";

const VICTORIA = [
  [140.9, -39.2],
  [150.0, -33.9],
];
const EMPTY = { type: "FeatureCollection", features: [] };
const ROUND = { "line-cap": "round", "line-join": "round" };
const NO_PHOTOS = [];
const CLICKABLE = ["trail-starts", "track-touch-area"];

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
  replayStep,
  fireAgeId,
  showFires,
  onShowFires,
  onSelectTrail,
}) {
  const mapRef = useRef(null);
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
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
  const placedPhotos = photos.filter((photo) => photo.location);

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
          const id = features?.[0]?.properties.id;
          const trail = id && trails.find(({ properties }) => properties.id === id);
          setHovered(trail ? { trail: trail.properties, lngLat } : null);
        }}
        onMouseOut={() => setHovered(null)}
        onClick={({ features }) => {
          const id = features?.[0]?.properties.id;
          if (!id) return;
          setHovered(null); // the map moves away from under the label
          onSelectTrail(id);
        }}
        onLoad={() => setLoaded(true)}
        // No target means the map never started. One missing tile is not a problem.
        onError={(event) => {
          if (!event.target) setFailed(true);
          else console.error(event.error);
        }}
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

        {placedPhotos.map((photo) => (
          <Marker
            key={photo.id}
            longitude={photo.location[0]}
            latitude={photo.location[1]}
            anchor="bottom"
          >
            <button
              className="photo-marker"
              aria-label={`Open photo: ${photoTitle(photo)}`}
              title={photoTitle(photo)}
              onClick={(event) => {
                event.stopPropagation(); // or the map would open a walk behind it
                onOpenPhoto(photo.id);
              }}
            >
              <CameraIcon />
            </button>
          </Marker>
        ))}

        {hovered && (
          <Popup
            longitude={hovered.lngLat.lng}
            latitude={hovered.lngLat.lat}
            closeButton={false}
            closeOnClick={false}
            offset={14}
          >
            <strong>{hovered.trail.name}</strong>
            <br />
            {hovered.trail.last_fire
              ? `Last recorded fire: ${hovered.trail.last_fire}`
              : "No recorded fire"}
          </Popup>
        )}
      </Map>

      {replayStep !== null && selectedFire && (
        // The key makes each year a new element, so each one animates in.
        <p className="replay-year" key={selectedFire.id}>
          <strong>{selectedFire.season}</strong>
          <span>
            <span
              className="dot"
              style={{ background: fireAge(selectedFire.season).colour }}
            />
            {fireTypeLabel(selectedFire.type)}, {replayStep + 1} of {trailFires.length}
          </span>
        </p>
      )}

      {failed && (
        <p className="map-problem" role="alert">
          The map could not be drawn in this browser. Everything else here still works.
        </p>
      )}

      <details className="legend" open={startsOpen}>
        <summary>{selectedId ? "Track last burnt" : "Last recorded fire"}</summary>
        <ul>
          {FIRE_AGES.map((age) => (
            <li key={age.id}>
              <span className="dot" style={{ background: age.colour }} />
              {age.label}
            </li>
          ))}
          {placedPhotos.length > 0 && (
            <li>
              <span className="photo-key">
                <CameraIcon />
              </span>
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
