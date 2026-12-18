import { suggestTrails } from "./filters.js";

const trails = ["Mount Beer Track", "Strawbeery Loop", "Beeripmo Walk"].map((name) => ({
  properties: { name },
}));
const names = (search, limit) =>
  suggestTrails(trails, search, limit).map((trail) => trail.properties.name);

test("suggests names that start with the text first", () => {
  expect(names(" BEER ")).toEqual(["Beeripmo Walk", "Mount Beer Track", "Strawbeery Loop"]);
});

test("suggests nothing for an empty search, and never too many", () => {
  expect(names("  ")).toEqual([]);
  expect(names("beer", 2)).toHaveLength(2);
});
