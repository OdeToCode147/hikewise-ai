const FIRE_TYPES = {
  bushfire: "Bushfire",
  burn: "Planned burn",
  unknown: "Fire, type not recorded",
};

export function fireTypeLabel(type) {
  return FIRE_TYPES[type];
}

export function fireName(fire) {
  return fire.name ?? "No name recorded";
}

export function formatDistance(metres) {
  return metres < 1000 ? `${metres} m` : `${(metres / 1000).toFixed(1)} km`;
}

export function photoTitle({ caption, plants }) {
  const plant = plants[0];
  return caption || plant?.common_name || plant?.name || "Photo from this walk";
}

export function formatPercent(percent) {
  return percent < 1 ? "under 1%" : `${Math.round(percent)}%`;
}

const LONG_DATE = { day: "numeric", month: "long", year: "numeric" };

export function formatDate(isoDate) {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString("en-AU", LONG_DATE);
}

/** The Melbourne date of a timestamp, wherever the reader is. */
export function formatTimestamp(timestamp) {
  return new Date(timestamp).toLocaleDateString("en-AU", {
    ...LONG_DATE,
    timeZone: "Australia/Melbourne",
  });
}

/** "21 km return, Grade 3", leaving out anything the source does not say. */
export function trailSummary({ stated_distance_km, distance_basis, grade }) {
  const distance =
    stated_distance_km === null
      ? null
      : [`${stated_distance_km} km`, distance_basis].filter(Boolean).join(" ");
  return [distance, grade].filter(Boolean).join(", ");
}
