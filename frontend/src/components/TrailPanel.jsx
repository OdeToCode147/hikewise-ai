import { useTrailDetail } from "../api.js";
import { trailSummary } from "../format.js";
import AskQuestion from "./AskQuestion.jsx";
import BurntTrack from "./BurntTrack.jsx";
import FireHistory from "./FireHistory.jsx";
import PhotoGallery from "./PhotoGallery.jsx";
import TrailFacts from "./TrailFacts.jsx";

export default function TrailPanel({
  walk,
  sections,
  fires,
  replay,
  selectedFireId,
  onSelectFire,
  photos,
  openPhotoId,
  onOpenPhoto,
  onBack,
}) {
  const trail = walk.properties;
  const detail = useTrailDetail(trail.id);

  return (
    <article className="trail">
      <button className="link back" onClick={onBack}>
        All walks
      </button>
      <h1>{trail.name}</h1>
      <p className="trail-summary">{trailSummary(trail)}</p>

      {sections && <BurntTrack trail={walk} sections={sections} />}

      <AskQuestion trailId={trail.id} />

      <h2>Fire history</h2>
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
          replay={replay}
          selectedFireId={selectedFireId}
          onSelect={onSelectFire}
        />
      )}

      <PhotoGallery
        trail={trail}
        photos={photos}
        openId={openPhotoId}
        onOpen={onOpenPhoto}
      />

      <h2>Official details</h2>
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

      <h2>Take it with you</h2>
      <p>
        <a href={`/data/trails/${trail.id}/track.gpx`} download={`${trail.name}.gpx`}>
          Download the track as a GPX file
        </a>{" "}
        for a GPS app or watch. It shows the mapped line only, not closures or hazards.
      </p>
    </article>
  );
}
