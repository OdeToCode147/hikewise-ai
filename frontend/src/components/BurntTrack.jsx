import { burntSummary, wholePercent } from "../burnt.js";
import { useCountUp } from "../motion.js";
import TrackShape from "./TrackShape.jsx";

/** The walk draws itself in its fire colours while the number counts up. */
export default function BurntTrack({ trail, sections }) {
  const summary = burntSummary(sections);
  const percent = wholePercent(summary?.percent ?? 0);
  const counted = useCountUp(percent);
  if (!summary) return null;

  return (
    <section className="burnt-track">
      <TrackShape
        track={trail.geometry}
        parts={summary.ages.flatMap((age) =>
          age.pieces.map(({ geometry }) => ({ geometry, colour: age.colour })),
        )}
      />
      <p>
        {/* Screen readers get the final number, not every step on the way. */}
        <strong aria-hidden="true">{Math.round(counted)}%</strong>
        <span className="visually-hidden">{percent}%</span>{" "}
        <span>of the mapped track is inside a recorded fire area</span>
      </p>
      <div className="burnt-bar" aria-hidden="true">
        {summary.ages.map((age) => (
          <span
            key={age.id}
            style={{ flexGrow: age.percent, background: age.colour }}
          />
        ))}
      </div>
      <ul>
        {summary.ages.map((age) => (
          <li key={age.id}>
            <span className="dot" style={{ background: age.colour }} />
            {age.label}: {wholePercent(age.percent)}%
          </li>
        ))}
      </ul>
      <p className="small">
        Coloured by the latest recorded fire. Not everything inside a fire area burnt.
      </p>
    </section>
  );
}
