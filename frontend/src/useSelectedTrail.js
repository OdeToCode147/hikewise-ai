import { useEffect, useState } from "react";

function readTrailId() {
  return new URLSearchParams(window.location.search).get("walk");
}

/** Keeps the chosen walk in the address bar, so links and the back button work. */
export function useSelectedTrail() {
  const [trailId, setTrailId] = useState(readTrailId);

  useEffect(() => {
    const onBack = () => setTrailId(readTrailId());
    window.addEventListener("popstate", onBack);
    return () => window.removeEventListener("popstate", onBack);
  }, []);

  function selectTrail(id) {
    window.history.pushState(null, "", id ? `?walk=${id}` : window.location.pathname);
    setTrailId(id);
  }

  return [trailId, selectTrail];
}
