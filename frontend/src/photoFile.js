import exifr from "exifr";

const MAX_SIDE = 1600;

/** What the photo itself says about where and when it was taken, if anything. */
export async function readDetails(file) {
  try {
    const details = await exifr.parse(file, { gps: true });
    const taken = details?.DateTimeOriginal;
    return {
      location:
        Number.isFinite(details?.latitude) && Number.isFinite(details?.longitude)
          ? { latitude: details.latitude, longitude: details.longitude }
          : null,
      takenOn:
        taken instanceof Date && !Number.isNaN(taken.getTime()) ? isoDay(taken) : "",
    };
  } catch {
    return { location: null, takenOn: "" }; // many photos have no such details
  }
}

/** Makes the photo smaller before sending, which saves the hiker's mobile data.
 * Drawing it again also leaves its hidden details behind. */
export async function shrink(file) {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error("unreadable"))),
      "image/jpeg",
      0.88,
    );
  });
}

/** A date as 2026-12-18, in the visitor's own time zone. */
export function isoDay(date) {
  const two = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}
