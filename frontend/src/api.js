import { useMutation, useQuery } from "@tanstack/react-query";

async function getJson(path) {
  const response = await fetch(`/api${path}`);
  if (!response.ok) {
    throw new Error(`${path} failed with ${response.status}`);
  }
  return response.json();
}

export function useAskQuestion(trailId) {
  return useMutation({
    mutationFn: async (question) => {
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
  return useQuery({ queryKey: ["trails"], queryFn: () => getJson("/trails/") });
}

/** Every walk, cut into pieces by the season each piece last burnt. */
export function useSections() {
  return useQuery({ queryKey: ["sections"], queryFn: () => getJson("/sections/") });
}

/** Rough shapes of every fire. Large, so only fetched when someone asks for it. */
export function useAllFires(enabled) {
  return useQuery({ queryKey: ["fires"], queryFn: () => getJson("/fires/"), enabled });
}

export function useTrailFires(trailId) {
  return useQuery({
    queryKey: ["trail-fires", trailId],
    queryFn: () => getJson(`/trails/${trailId}/fires/`),
    enabled: trailId !== null,
  });
}

export function useTrailDetail(trailId) {
  return useQuery({
    queryKey: ["trail-detail", trailId],
    queryFn: () => getJson(`/trails/${trailId}/`),
    enabled: trailId !== null,
    retry: false,
  });
}
