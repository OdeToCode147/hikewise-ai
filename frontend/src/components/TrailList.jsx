import { GRADES, LENGTHS } from "../filters.js";
import { FIRE_AGES, fireAge } from "../fireAge.js";
import { trailSummary } from "../format.js";

function Filter({ label, name, value, anyLabel, options, onFilter }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onFilter(name, event.target.value)}>
        <option value="">{anyLabel}</option>
        {options.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

export default function TrailList({
  trails,
  total,
  filters,
  onFilter,
  onClear,
  onSelect,
}) {
  const filtering = Object.values(filters).some(Boolean);

  return (
    <>
      <section className="filters">
        <h1>Walks in Victoria’s state forests</h1>
        <label className="wide">
          Find a walk
          <input
            type="search"
            placeholder="Try Beeripmo"
            value={filters.search}
            onChange={(event) => onFilter("search", event.target.value)}
          />
        </label>
        <Filter
          label="Last fire"
          name="fire"
          value={filters.fire}
          anyLabel="Any time"
          options={FIRE_AGES}
          onFilter={onFilter}
        />
        <Filter
          label="Length"
          name="length"
          value={filters.length}
          anyLabel="Any"
          options={LENGTHS}
          onFilter={onFilter}
        />
        <Filter
          label="Grade"
          name="grade"
          value={filters.grade}
          anyLabel="Any"
          options={GRADES}
          onFilter={onFilter}
        />
        <p className="wide" role="status">
          Showing {trails.length} of {total} walks.{" "}
          {filtering && (
            <button className="link" onClick={onClear}>
              Clear filters
            </button>
          )}
        </p>
      </section>

      {trails.length === 0 && (
        <p className="note">
          No walk matches. National park walks are not included yet.
        </p>
      )}
      <ul className="trails">
        {trails.map((trail) => {
          const age = fireAge(trail.last_fire);
          return (
            <li key={trail.id}>
              <button onClick={() => onSelect(trail.id)}>
                <span className="trail-name">{trail.name}</span>
                <span className="trail-summary">{trailSummary(trail)}</span>
                <span className="trail-fire">
                  <span className="dot" style={{ background: age.colour }} />
                  {trail.last_fire
                    ? `Last recorded fire: ${trail.last_fire}`
                    : age.label}
                </span>
                {trail.closure_status && (
                  <span className="tag">Has an official notice</span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
    </>
  );
}
