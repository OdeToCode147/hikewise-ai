import { FIRE_AGES, fireAge } from "./fireAge.js";

const EARTH_RADIUS_M = 6371008.8;
const radians = (degrees) => (degrees * Math.PI) / 180;

/** Metres between two [longitude, latitude] points, over the curve of the Earth. */
function metresBetween([fromLongitude, fromLatitude], [toLongitude, toLatitude]) {
  const a =
    Math.sin(radians(toLatitude - fromLatitude) / 2) ** 2 +
    Math.cos(radians(fromLatitude)) *
      Math.cos(radians(toLatitude)) *
      Math.sin(radians(toLongitude - fromLongitude) / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.sqrt(a));
}

export function linesOf({ type, coordinates }) {
  return type === "LineString" ? [coordinates] : coordinates;
}

function lengthOf(geometry) {
  return linesOf(geometry).reduce(
    (total, line) =>
      total +
      line
        .slice(1)
        .reduce((sum, point, index) => sum + metresBetween(line[index], point), 0),
    0,
  );
}

/**
 * How much of a walk is inside a recorded fire, and how long ago each part burnt.
 * `sections` is the walk cut into pieces by the season each piece last burnt.
 * Use the percentages and not the metres: these lines are simplified for drawing, which
 * can shorten a small walk a lot. The exact distances come from the database.
 */
export function burntSummary(sections) {
  const pieces = sections.map(({ geometry, properties }) => ({
    geometry,
    metres: lengthOf(geometry),
    age: fireAge(properties.last_burnt),
  }));
  const total = pieces.reduce((sum, piece) => sum + piece.metres, 0);
  if (total === 0) return null;

  const ages = FIRE_AGES.map((age) => {
    const ofThisAge = pieces.filter((piece) => piece.age.id === age.id);
    const metres = ofThisAge.reduce((sum, piece) => sum + piece.metres, 0);
    return { ...age, percent: (100 * metres) / total, pieces: ofThisAge };
  }).filter((age) => age.percent > 0);

  const unburnt = ages.find((age) => age.id === "none")?.percent ?? 0;
  return { ages, percent: 100 - unburnt };
}

/** Never rounds up to 100% or down to 0%, because both would be untrue. */
export function wholePercent(percent) {
  if (percent > 0 && percent < 1) return 1;
  if (percent > 99 && percent < 100) return 99;
  return Math.round(percent);
}
