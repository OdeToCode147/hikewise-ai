import { linesOf } from "../burnt.js";

/** Draws a walk as a small picture, with coloured parts on top, such as a fire. */
export default function TrackShape({ track, parts = [] }) {
  const points = linesOf(track).flat();
  const longitudes = points.map(([longitude]) => longitude);
  const latitudes = points.map(([, latitude]) => latitude);
  const west = Math.min(...longitudes);
  const north = Math.max(...latitudes);

  // A degree of longitude is shorter than a degree of latitude in Victoria.
  const squash = Math.cos((north * Math.PI) / 180);
  const width = (Math.max(...longitudes) - west) * squash;
  const height = north - Math.min(...latitudes);
  const scale = 100 / Math.max(width, height);

  function path(geometry) {
    return linesOf(geometry)
      .map((line) =>
        line
          .map(([longitude, latitude], index) => {
            const x = (longitude - west) * squash * scale;
            const y = (north - latitude) * scale;
            return `${index ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`;
          })
          .join(""),
      )
      .join("");
  }

  return (
    <svg
      className="track-shape"
      viewBox={`-4 -4 ${width * scale + 8} ${height * scale + 8}`}
      aria-hidden="true"
    >
      <path d={path(track)} className="track" />
      {parts.map(({ geometry, colour }, index) => (
        // pathLength makes every line "1" long, so one animation can draw them all.
        <path
          key={index}
          d={path(geometry)}
          pathLength="1"
          stroke={colour}
          className="burnt"
        />
      ))}
    </svg>
  );
}
