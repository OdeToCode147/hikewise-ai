import { Link } from "react-router";

import { useTrailFires, useTrails } from "../api.js";
import Credits from "../components/Credits.jsx";
import TrackShape from "../components/TrackShape.jsx";
import TrailSearch from "../components/TrailSearch.jsx";
import { FIRE_AGES, fireAge } from "../fireAge.js";
import { fireTypeLabel, formatDistance } from "../format.js";
import { useSeen } from "../motion.js";

const BEERIPMO = "2250";

function Hero({ trails }) {
  return (
    <section className="hero">
      <div className="hero-photo" />
      <h1>See which fires have crossed your walk</h1>
      <p>
        Official fire records since 1939, matched to{" "}
        {trails.length ? `${trails.length} walks` : "walks"} in Victoria’s state forests.
      </p>
      <TrailSearch trails={trails} />
    </section>
  );
}

/** Doubles as the colour key and as a way into the map. */
function FireAgeChart({ trails }) {
  const [list, seen] = useSeen();
  const counts = FIRE_AGES.map((age) => ({
    ...age,
    count: trails.filter((trail) => fireAge(trail.last_fire).id === age.id).length,
  }));
  const largest = Math.max(...counts.map((age) => age.count));

  return (
    <ul className={`age-chart ${seen}`} ref={list}>
      {counts.map((age, index) => (
        <li key={age.id} style={{ "--order": index }}>
          <Link to={`/map?fire=${age.id}`}>
            <span className="age-label">{age.label}</span>
            <span className="age-bar">
              <span
                style={{
                  background: age.colour,
                  width: `${(100 * age.count) / largest}%`,
                }}
              />
            </span>
            <span className="age-count">
              {age.count} {age.count === 1 ? "walk" : "walks"}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function ExampleWalk({ trail }) {
  const { data } = useTrailFires(BEERIPMO);
  return data ? <ExampleFires trail={trail} fires={data.fires} /> : null;
}

function ExampleFires({ trail, fires }) {
  const [list, seen] = useSeen();

  return (
    <section>
      <h2>One walk, {fires.length} recorded fires</h2>
      <p>
        {trail.properties.name}, west of Ballarat. The coloured part is the track inside
        each fire’s mapped area.
      </p>
      <ul className={`example ${seen}`} ref={list}>
        {fires.map((fire, index) => (
          <li key={fire.id} style={{ "--order": index }}>
            <TrackShape
              track={trail.geometry}
              parts={[
                { geometry: fire.burnt_track, colour: fireAge(fire.season).colour },
              ]}
            />
            <strong>{fire.season}</strong>
            <span>
              {fireTypeLabel(fire.type)}, {formatDistance(fire.overlap_m)}
            </span>
          </li>
        ))}
      </ul>
      <Link to={`/map?walk=${BEERIPMO}`}>See Beeripmo Walk on the map</Link>
    </section>
  );
}

export default function HomePage() {
  const trails = useTrails();
  const features = trails.data?.features ?? [];
  const example = features.find((trail) => trail.properties.id === BEERIPMO);

  return (
    <>
      <main>
        <Hero trails={features} />
        <div className="page">
          <section>
            <h2>When did fire last cross each walk?</h2>
            <p>Choose a row to see those walks on the map.</p>
            {trails.isPending && <p className="note">Loading walks…</p>}
            {trails.isError && (
              <p className="note" role="alert">
                The walks could not be loaded.{" "}
                <button className="link" onClick={() => trails.refetch()}>
                  Try again
                </button>
              </p>
            )}
            {trails.data && (
              <FireAgeChart trails={features.map((trail) => trail.properties)} />
            )}
            <p className="small">
              Years are fire seasons, from July to June. Records can have gaps,
              especially for older fires.
            </p>
          </section>
          {example && <ExampleWalk trail={example} />}
          <section>
            <h2>What it will not tell you</h2>
            <p>
              Hikewise shows the past. It does not know today’s fires, weather or
              closures, and it never says a walk is safe.{" "}
              <Link to="/about">Read how it works</Link>.
            </p>
          </section>
        </div>
      </main>
      <Credits />
      <p className="credits photo-credit">
        Photo:{" "}
        <a href="https://commons.wikimedia.org/wiki/File:The_Pinnacle,_Grampians_National_Park_Sunrise.jpg">
          The Pinnacle, Grampians National Park
        </a>{" "}
        by Joshua Tagicakibau,{" "}
        <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>,
        cropped and resized.
      </p>
    </>
  );
}
