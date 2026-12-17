import { formatDistance, formatPercent, formatTimestamp, trailSummary } from "./format.js";

test("short distances use metres and long ones use kilometres", () => {
  expect(formatDistance(250)).toBe("250 m");
  expect(formatDistance(18600)).toBe("18.6 km");
});

test("a small overlap is never rounded down to nothing", () => {
  expect(formatPercent(0.2)).toBe("under 1%");
  expect(formatPercent(35.4)).toBe("35%");
});

test("the summary leaves out what the source does not say", () => {
  expect(
    trailSummary({ stated_distance_km: 21, distance_basis: "return", grade: "Grade 3" }),
  ).toBe("21 km return, Grade 3");
  expect(
    trailSummary({ stated_distance_km: null, distance_basis: "return", grade: "" }),
  ).toBe("");
});

test("a late UTC timestamp shows the Melbourne date", () => {
  expect(formatTimestamp("2026-12-17T13:48:52Z")).toBe("18 December 2026");
});
