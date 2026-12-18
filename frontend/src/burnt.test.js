import { burntSummary, wholePercent } from "./burnt.js";
import { currentSeason } from "./fireAge.js";

// Straight up a line of longitude, so half the latitude is half the length.
function piece(last_burnt, from, to) {
  return {
    geometry: { type: "MultiLineString", coordinates: [[[143, from], [143, to]]] },
    properties: { last_burnt },
  };
}

test("works out how much of a walk is inside a recorded fire", () => {
  const { percent, ages } = burntSummary([
    piece(currentSeason(), -37, -37.01),
    piece(1939, -37.01, -37.02),
    piece(null, -37.02, -37.04),
  ]);

  expect(percent).toBeCloseTo(50);
  expect(ages.map((age) => age.id)).toEqual(["recent", "oldest", "none"]);
  expect(ages[0].percent).toBeCloseTo(25);
});

test("a walk with no recorded fire is 0%", () => {
  expect(burntSummary([piece(null, -37, -37.01)]).percent).toBeCloseTo(0);
});

test("a walk with no mapped track has no summary", () => {
  expect(burntSummary([])).toBeNull();
});

test("rounding never claims all or none when that is not true", () => {
  expect([0, 0.2, 35.4, 99.7, 100].map(wholePercent)).toEqual([0, 1, 35, 99, 100]);
});
