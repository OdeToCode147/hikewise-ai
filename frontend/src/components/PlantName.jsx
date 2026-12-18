const STATUS = {
  threatened: "Threatened",
  invasive: "Invasive",
  introduced: "Introduced, not native",
  native: "Native",
  uncertain: "Origin uncertain",
};

const VERDICT = {
  confirmed: "Confirmed by visitors",
  disputed: "Disputed by visitors",
};

/** PlantNet's score in words, because a number alone is easy to misread. */
function certainty(score) {
  if (score >= 0.7) return "Likely";
  if (score >= 0.3) return "Possibly";
  return "Weak guess:";
}

export default function PlantName({ plant, children }) {
  const { official } = plant;
  return (
    <div className="plant">
      <p>
        {certainty(plant.score)}{" "}
        <strong>{plant.common_name || <i>{plant.name}</i>}</strong>{" "}
        <span className="plant-score">{Math.round(plant.score * 100)}% match</span>
      </p>
      {plant.common_name && (
        <p>
          <i>{plant.name}</i>
        </p>
      )}
      <p className="plant-tags">
        <span className={`plant-tag ${official?.status ?? "uncertain"}`}>
          {official ? STATUS[official.status] : "Not on Victoria’s plant list"}
        </span>
        {VERDICT[plant.verdict] && (
          <span className="plant-tag">{VERDICT[plant.verdict]}</span>
        )}
      </p>
      {official?.ffg && (
        <p className="small">Victorian law lists it as {official.ffg.toLowerCase()}.</p>
      )}
      {official?.epbc && (
        <p className="small">National law lists it as {official.epbc.toLowerCase()}.</p>
      )}
      {official?.has_threatened_form && official.status !== "threatened" && (
        <p className="small">
          Some forms of this plant are threatened. A photo cannot tell them apart.
        </p>
      )}
      {["invasive", "introduced"].includes(official?.status) && official.weed_rating && (
        <p className="small">
          Official weed rating: {official.weed_rating.toLowerCase()}.
          {official.is_declared_weed && " It is a declared noxious weed in Victoria."}
        </p>
      )}
      {official && (
        <p className="small">
          <a href={official.url}>About this plant on VicFlora</a>
        </p>
      )}
      {children}
    </div>
  );
}

export function PlantCredit() {
  return (
    <p className="small">
      Plant names are suggested by <a href="https://plantnet.org/">Pl@ntNet</a> and can be
      wrong. Never eat a plant because of a photo match. Native and threatened status
      comes from <a href="https://vicflora.rbg.vic.gov.au/">VicFlora</a>. Weed ratings come
      from{" "}
      <a href="https://www.environment.vic.gov.au/invasive-plants-and-animals/weed-risk-ratings">
        Victoria’s 2022 weed list
      </a>
      , © State of Victoria (DEECA). Both are CC BY 4.0.
    </p>
  );
}
