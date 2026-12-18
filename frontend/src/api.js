import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

/*
 * The map's data is saved as files (see export_site_data in the backend), so the
 * site is fast and works even while the server sleeps. Only questions use the API.
 */
async function getJson(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`${path} failed with ${response.status}`);
  }
  return response.json();
}

// The free server sleeps when nobody uses it, and takes up to a minute to wake.
const ASSISTANT = {
  queryKey: ["assistant"],
  queryFn: () => getJson("/api/assistant/"),
  retry: 15,
  retryDelay: 6000,
};

/** Wakes the server as soon as it is used, and says when it can answer. */
export function useAssistant() {
  return useQuery(ASSISTANT);
}

/** Waits until the server is awake, whether or not the assistant is switched on. */
export function wakeServer(queryClient) {
  return queryClient.ensureQueryData(ASSISTANT);
}

export function useAskQuestion(trailId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (question) => {
      const { available } = await wakeServer(queryClient);
      if (!available) throw new Error("not_set_up");
      const response = await fetch(`/api/trails/${trailId}/questions/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.reason ?? "unavailable");
      return body;
    },
  });
}

export function useTrails() {
  return useQuery({ queryKey: ["trails"], queryFn: () => getJson("/data/trails.json") });
}

/** Every walk, cut into pieces by the season each piece last burnt. */
export function useSections() {
  return useQuery({ queryKey: ["sections"], queryFn: () => getJson("/data/sections.json") });
}

/** Rough shapes of every fire. Large, so only fetched when someone asks for it. */
export function useAllFires(enabled) {
  return useQuery({ queryKey: ["fires"], queryFn: () => getJson("/data/fires.json"), enabled });
}

export function useTrailFires(trailId) {
  return useQuery({
    queryKey: ["trail-fires", trailId],
    queryFn: () => getJson(`/data/trails/${trailId}/fires.json`),
    enabled: trailId !== null,
  });
}

export function useTrailDetail(trailId) {
  return useQuery({
    queryKey: ["trail-detail", trailId],
    queryFn: () => getJson(`/data/trails/${trailId}/detail.json`),
    enabled: trailId !== null,
    retry: false,
  });
}
