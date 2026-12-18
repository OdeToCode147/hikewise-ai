import { fireAge } from "../fireAge.js";
import { fireName, fireTypeLabel, formatDate, formatDistance, formatPercent } from "../format.js";

export default function FireHistory({ fires, replay, selectedFireId, onSelect }) {
  if (fires.length === 0) {
    return (
      <p>
        No recorded fire crosses this walk. Records can have gaps, especially for
        older fires.
      </p>
    );
  }

  return (
    <>
      <p>
        {fires.length === 1
          ? "One recorded fire crosses this walk."
          : `${fires.length} recorded fires cross this walk.`}{" "}
        Select one to see it on the map.
      </p>
      {fires.length > 1 && (
        <button
          className="replay"
          onClick={replay.step === null ? replay.play : () => onSelect(null)}
        >
          {replay.step === null ? "Play the fires in order" : "Stop"}
        </button>
      )}
      <ul className="fires">
        {fires.map((fire, index) => {
          const selected = fire.id === selectedFireId;
          return (
            <li key={fire.id}>
              <button
                className="fire"
                style={{ "--fire": fireAge(fire.season).colour, "--order": index }}
                aria-pressed={selected}
                onClick={() => onSelect(selected ? null : fire.id)}
              >
                <span className="fire-year">{fire.season}</span>
                <span className="fire-type">{fireTypeLabel(fire.type)}</span>
                <span className="fire-name">{fireName(fire)}</span>
                <span className="fire-bar" aria-hidden="true">
                  <span style={{ width: `${fire.overlap_percent}%` }} />
                </span>
                <span className="fire-overlap">
                  Crossed {formatDistance(fire.overlap_m)} of the track (
                  {formatPercent(fire.overlap_percent)})
                </span>
                <span className="fire-date">
                  {fire.start_date
                    ? `Started ${formatDate(fire.start_date)}`
                    : "Start date not recorded"}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      <p className="small">
        Years are fire seasons, so a fire from late 2019 is listed under 2020.
      </p>
    </>
  );
}
