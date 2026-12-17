import { useState } from "react";

import { trailSummary } from "../format.js";

export default function TrailList({ trails, onSelect }) {
  const [search, setSearch] = useState("");
  const matches = trails.filter((trail) =>
    trail.name.toLowerCase().includes(search.trim().toLowerCase()),
  );

  return (
    <>
      <section className="intro">
        <h2>Which fires have crossed your walk?</h2>
        <p>
          Pick one of {trails.length} walks in Victoria’s state forests. Fire records
          go back to 1903.
        </p>
        <label htmlFor="search">Find a walk</label>
        <input
          id="search"
          type="search"
          placeholder="Try Beeripmo"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </section>

      {matches.length === 0 ? (
        <p className="note">
          No walk matches “{search}”. National park walks are not included yet.
        </p>
      ) : (
        <ul className="trails">
          {matches.map((trail) => (
            <li key={trail.id}>
              <button onClick={() => onSelect(trail.id)}>
                <span className="trail-name">{trail.name}</span>
                <span className="trail-summary">{trailSummary(trail)}</span>
                {trail.closure_status && (
                  <span className="tag">Has an official notice</span>
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
