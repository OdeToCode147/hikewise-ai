import { useState } from "react";
import { useNavigate } from "react-router";

import { suggestTrails } from "../filters.js";
import { fireAge } from "../fireAge.js";
import { trailSummary } from "../format.js";
import Highlighted from "./Highlighted.jsx";
import TrackShape from "./TrackShape.jsx";

/** The homepage search. It suggests walks while you type. Enter without choosing one
 * opens the map with every match. */
export default function TrailSearch({ trails }) {
  const navigate = useNavigate();
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);

  const search = text.trim();
  const matches = suggestTrails(trails, search);
  const showing = open && search !== "" && trails.length > 0;

  const openWalk = (trail) => navigate(`/map?walk=${trail.properties.id}`);

  function onKeyDown(event) {
    if (event.key === "Escape" && showing) {
      event.preventDefault(); // or the browser would also empty the box
      setOpen(false);
    }
    const move = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (move && matches.length > 0) {
      event.preventDefault();
      setOpen(true);
      // -1 is the search box itself, so the arrows can also go back to it.
      const places = matches.length + 1;
      setActive((now) => ((now + 1 + move + places) % places) - 1);
    }
  }

  function onSubmit(event) {
    event.preventDefault();
    if (showing && matches[active]) openWalk(matches[active]);
    else navigate(search ? `/map?search=${encodeURIComponent(search)}` : "/map");
  }

  return (
    <form onSubmit={onSubmit} role="search">
      <label htmlFor="search">Find a walk</label>
      <input
        id="search"
        type="search"
        placeholder="Try Beeripmo"
        autoComplete="off"
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={showing && matches.length > 0}
        aria-controls="suggestions"
        aria-activedescendant={
          showing && active >= 0 ? `suggestion-${active}` : undefined
        }
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          setOpen(true);
          setActive(-1);
        }}
        onKeyDown={onKeyDown}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
      />
      <button type="submit">Search the map</button>

      <p className="visually-hidden" role="status">
        {showing && matches.length > 0 &&
          `${matches.length} ${matches.length === 1 ? "suggestion" : "suggestions"}. Use the arrow keys to choose.`}
      </p>
      {showing && (
        <div className="suggestions">
          <ul id="suggestions" role="listbox" aria-label="Matching walks">
            {matches.map((trail, index) => {
              const { id, name, last_fire } = trail.properties;
              const age = fireAge(last_fire);
              return (
                <li
                  key={id}
                  id={`suggestion-${index}`}
                  role="option"
                  aria-selected={index === active}
                  // Keeps the box focused, or the list would close before the click.
                  onMouseDown={(event) => event.preventDefault()}
                  onMouseEnter={() => setActive(index)}
                  onClick={() => openWalk(trail)}
                >
                  <TrackShape track={trail.geometry} />
                  <span className="trail-name">
                    <Highlighted name={name} search={search} />
                  </span>
                  <span className="trail-summary">{trailSummary(trail.properties)}</span>
                  <span className="suggestion-fire">
                    <span className="dot" style={{ background: age.colour }} />
                    {last_fire ? `Last fire ${last_fire}` : "No recorded fire"}
                  </span>
                </li>
              );
            })}
          </ul>
          {matches.length === 0 && (
            <p>No walk matches. National park walks are not included yet.</p>
          )}
        </div>
      )}
    </form>
  );
}
