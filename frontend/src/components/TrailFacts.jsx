import { formatDate, formatTimestamp } from "../format.js";

const FACTS = [
  ["experience", "Experience"],
  ["gradient", "Gradient"],
  ["steps", "Steps"],
  ["track_quality", "Track"],
  ["signage", "Signs"],
];

function ClosureNotice({ closure }) {
  return (
    <div className="closure">
      <strong>Official notice: {closure.status.toLowerCase()}</strong>
      {closure.description && <p>{closure.description}</p>}
      <p>
        {closure.start && `From ${formatDate(closure.start)}. `}
        {closure.expected_end &&
          `Expected to end ${formatDate(closure.expected_end)}. `}
        This notice may be out of date, so check the official page.
      </p>
    </div>
  );
}

export default function TrailFacts({ detail }) {
  return (
    <>
      {detail.closure ? (
        <ClosureNotice closure={detail.closure} />
      ) : (
        <p>No closure notice in our copy of the data. That does not mean it is open.</p>
      )}
      <dl className="facts">
        {FACTS.filter(([key]) => detail[key]).map(([key, label]) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>{detail[key]}</dd>
          </div>
        ))}
      </dl>
      {detail.walk_description && <p>{detail.walk_description}</p>}
      <p className="small">
        Source: <a href={detail.source.url}>{detail.source.title}</a>, downloaded{" "}
        {formatTimestamp(detail.source.fetched_at)}.
      </p>
    </>
  );
}
