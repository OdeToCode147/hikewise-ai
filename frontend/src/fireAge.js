/*
 * One set of colours for "how long ago did this burn?", used by the map, the
 * lists and the homepage. The colours are checked for colour blindness.
 * Unburnt is blue, not green, so nobody reads it as "safe".
 */

/** Fire seasons run from July to June and are named after the year they end. */
export function currentSeason(today = new Date()) {
  return today.getFullYear() + (today.getMonth() >= 6 ? 1 : 0);
}

export function fireAges(season = currentSeason()) {
  const recent = season - 3;
  const middle = season - 10;
  const older = season - 25;
  return [
    { id: "recent", label: `${recent} or later`, from: recent, colour: "#7a1d06" },
    {
      id: "middle",
      label: `${middle} to ${recent - 1}`,
      from: middle,
      colour: "#bf4310",
    },
    {
      id: "older",
      label: `${older} to ${middle - 1}`,
      from: older,
      colour: "#e87a33",
    },
    { id: "oldest", label: `Before ${older}`, from: 0, colour: "#e8a86c" },
    { id: "none", label: "No recorded fire", from: null, colour: "#2563eb" },
  ];
}

export const FIRE_AGES = fireAges();

export function fireAge(season, ages = FIRE_AGES) {
  return season === null
    ? ages.at(-1)
    : ages.find((age) => age.from !== null && season >= age.from);
}

/** The same rule written for the map, which colours shapes on its own. */
export function colourBy(property) {
  const [recent, middle, older, oldest, none] = FIRE_AGES;
  return [
    "case",
    ["==", ["get", property], null],
    none.colour,
    [
      "step",
      ["to-number", ["get", property]],
      oldest.colour,
      older.from,
      older.colour,
      middle.from,
      middle.colour,
      recent.from,
      recent.colour,
    ],
  ];
}
