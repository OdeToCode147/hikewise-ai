import { lazy, Suspense, useMemo, useState } from "react";
import { useSearchParams } from "react-router";

import { useAllFires, useSections, useTrailFires, useTrails } from "../api.js";
import Credits from "../components/Credits.jsx";
import TrailList from "../components/TrailList.jsx";
import TrailPanel from "../components/TrailPanel.jsx";
import { readFilters, trailMatches } from "../filters.js";
import { useReplay } from "../motion.js";
import { useGallery } from "../photoApi.js";

const NO_FIRES = [];

// Map libraries are large, so the homepage does not have to wait for one.
const TrailMap = lazy(() => import("../components/TrailMap.jsx"));

export default function MapPage() {
  // The walk and the filters live in the address bar, so links can be shared.
  const [params, setParams] = useSearchParams();
  const [fireId, setFireId] = useState(null);
  const [showFires, setShowFires] = useState(true);
  const [photoId, setPhotoId] = useState(null);

  const trailId = params.get("walk");
  const filters = readFilters(params);

  const trails = useTrails();
  const sections = useSections();
  const trailFires = useTrailFires(trailId);
  const gallery = useGallery();
  const trailPhotos = useMemo(
    () => gallery.data?.filter((photo) => photo.trail_id === trailId),
    [gallery.data, trailId],
  );

  const all = trails.data?.features ?? [];
  const selected = all.find((trail) => trail.properties.id === trailId);
  const matches = all.filter((trail) => trailMatches(trail.properties, filters));
  const allFires = useAllFires(showFires && !selected);
  const walkFires = (selected && trailFires.data?.fires) || NO_FIRES;
  const replay = useReplay(walkFires, setFireId);
  const walkSections = useMemo(
    () => sections.data?.features.filter(({ properties }) => properties.id === trailId),
    [sections.data, trailId],
  );

  function setParam(name, value, options) {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value);
    else next.delete(name);
    setParams(next, options);
  }

  function chooseFire(id) {
    replay.stop();
    setFireId(id);
  }

  function chooseTrail(id) {
    chooseFire(null);
    setPhotoId(null);
    setParam("walk", id);
  }

  // Typing should not add a browser history entry for every letter.
  const changeFilter = (name, value) => setParam(name, value, { replace: true });

  return (
    <div className="map-page">
      <main className="panel">
        {trails.isPending && <p className="note">Loading walks…</p>}
        {trails.isError && (
          <p className="note" role="alert">
            The walks could not be loaded.{" "}
            <button className="link" onClick={() => trails.refetch()}>
              Try again
            </button>
          </p>
        )}
        {trails.data &&
          (selected ? (
            <TrailPanel
              key={trailId}
              walk={selected}
              sections={walkSections}
              fires={trailFires}
              replay={replay}
              selectedFireId={fireId}
              onSelectFire={chooseFire}
              photos={{ ...gallery, data: trailPhotos }}
              openPhotoId={photoId}
              onOpenPhoto={setPhotoId}
              onBack={() => chooseTrail(null)}
            />
          ) : (
            <TrailList
              trails={matches.map((trail) => trail.properties)}
              total={all.length}
              filters={filters}
              onFilter={changeFilter}
              onClear={() => setParams({}, { replace: true })}
              onSelect={chooseTrail}
            />
          ))}
        <Credits />
      </main>

      <Suspense fallback={<div className="map note">Loading map…</div>}>
        <TrailMap
          trails={matches}
          sections={sections.data}
          selectedTrail={selected}
          trailFires={walkFires}
          replayStep={replay.step}
          allFires={allFires.data}
          photos={trailPhotos}
          onOpenPhoto={setPhotoId}
          selectedFireId={fireId}
          fireAgeId={filters.fire}
          showFires={showFires}
          onShowFires={setShowFires}
          onSelectTrail={chooseTrail}
        />
      </Suspense>
    </div>
  );
}
