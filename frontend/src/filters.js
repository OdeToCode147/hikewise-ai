import { fireAge } from "./fireAge.js";

export const LENGTHS = [
  { id: "short", label: "Under 2 km", fits: (km) => km < 2 },
  { id: "medium", label: "2 to 8 km", fits: (km) => km >= 2 && km <= 8 },
  { id: "long", label: "Over 8 km", fits: (km) => km > 8 },
];

// The source splits grade 2 into 2.1 and 2.2, so match on the first digit.
export const GRADES = [1, 2, 3, 4, 5].map((number) => ({
  id: String(number),
  label: `Grade ${number}`,
}));

export function readFilters(params) {
  return Object.fromEntries(
    ["search", "fire", "grade", "length"].map((name) => [name, params.get(name) ?? ""]),
  );
}

export function trailMatches(trail, { search, fire, grade, length }) {
  return (
    trail.name.toLowerCase().includes(search.trim().toLowerCase()) &&
    (!fire || fireAge(trail.last_fire).id === fire) &&
    (!grade || trail.grade.startsWith(`Grade ${grade}`)) &&
    (!length ||
      LENGTHS.some(
        ({ id, fits }) => id === length && fits(trail.stated_distance_km),
      ))
  );
}
