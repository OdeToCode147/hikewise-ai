import { currentSeason, fireAge, fireAges } from "./fireAge.js";

test("a fire season starts in July and is named after the year it ends", () => {
  expect(currentSeason(new Date(2026, 5, 30))).toBe(2026);
  expect(currentSeason(new Date(2026, 6, 1))).toBe(2027);
});

test("each season falls in one group, including the edges", () => {
  const ages = fireAges(2027);
  const idOf = (season) => fireAge(season, ages).id;

  expect([2027, 2024].map(idOf)).toEqual(["recent", "recent"]);
  expect([2023, 2017].map(idOf)).toEqual(["middle", "middle"]);
  expect([2016, 2002].map(idOf)).toEqual(["older", "older"]);
  expect([2001, 1903].map(idOf)).toEqual(["oldest", "oldest"]);
  expect(idOf(null)).toBe("none");
});
