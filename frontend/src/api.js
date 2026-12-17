import { useQuery } from "@tanstack/react-query";

async function getJson(path) {
  const response = await fetch(`/api${path}`);
  if (!response.ok) {
    throw new Error(`${path} failed with ${response.status}`);
  }
  return response.json();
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
