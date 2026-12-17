import { useTrailDetail } from "../api.js";
import { trailSummary } from "../format.js";
import FireHistory from "./FireHistory.jsx";
import TrailFacts from "./TrailFacts.jsx";

export default function TrailPanel({
  trail,
  fires,
  selectedFireId,
  onSelectFire,
  onBack,
}) {
  const detail = useTrailDetail(trail.id);

  return (
    <article className="trail">
      <button className="link back" onClick={onBack}>
        All walks
      </button>
      <h2>{trail.name}</h2>
      <p className="trail-summary">{trailSummary(trail)}</p>

      <h3>Fire history</h3>
      {fires.isPending && <p className="note">Loading fires…</p>}
      {fires.isError && (
        <p className="note" role="alert">
          The fire history could not be loaded.{" "}
          <button className="link" onClick={() => fires.refetch()}>
            Try again
          </button>
        </p>
      )}
      {fires.data && (
        <FireHistory
          fires={fires.data.fires}
          selectedFireId={selectedFireId}
          onSelect={onSelectFire}
        />
      )}

      <h3>Official details</h3>
      {detail.isPending && <p className="note">Loading details…</p>}
      {detail.isError && (
        <p className="note">
          Details and closure notices are not available here. Check{" "}
          <a href="https://www.ffm.vic.gov.au/permits-and-regulations/closures-of-parks-and-forests">
            forest closures
          </a>
          .
        </p>
      )}
      {detail.data && <TrailFacts detail={detail.data} />}
    </article>
  );
}
