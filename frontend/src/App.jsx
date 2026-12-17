import { useState } from "react";

import { useTrailFires, useTrails } from "./api.js";
import TrailList from "./components/TrailList.jsx";
import TrailMap from "./components/TrailMap.jsx";
import TrailPanel from "./components/TrailPanel.jsx";
import { useSelectedTrail } from "./useSelectedTrail.js";

export default function App() {
  const [trailId, selectTrail] = useSelectedTrail();
  const [fireId, setFireId] = useState(null);
  const trails = useTrails();
  const trailFires = useTrailFires(trailId);

  const trail = trails.data?.features.find(
    (feature) => feature.properties.id === trailId,
  );

  function chooseTrail(id) {
    setFireId(null);
    selectTrail(id);
  }

  return (
    <div className="app">
      <header className="masthead">
        <img src="/logo.svg" alt="" width="44" height="28" />
        <h1>Hikewise</h1>
      </header>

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
          (trail ? (
            <TrailPanel
              key={trailId}
              trail={trail.properties}
              fires={trailFires}
              selectedFireId={fireId}
              onSelectFire={setFireId}
              onBack={() => chooseTrail(null)}
            />
          ) : (
            <TrailList
              trails={trails.data.features.map((feature) => feature.properties)}
              onSelect={chooseTrail}
            />
          ))}
        <footer className="credits">
          <p>
            Never use this site to decide if a walk is safe. Check{" "}
            <a href="https://www.emergency.vic.gov.au">VicEmergency</a> and{" "}
            <a href="https://www.ffm.vic.gov.au/permits-and-regulations/closures-of-parks-and-forests">
              forest closures
            </a>{" "}
            before you go.
          </p>
          <p>
            Walks and fires © State of Victoria (DEECA),{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>,
            filtered and simplified.
          </p>
        </footer>
      </main>

      <TrailMap
        trails={trails.data}
        selectedTrail={trail}
        fires={trail ? (trailFires.data?.fires ?? []) : []}
        selectedFireId={fireId}
        onSelectTrail={chooseTrail}
      />
    </div>
  );
}
