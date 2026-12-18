import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { wakeServer } from "./api.js";

const GALLERY = ["gallery"];

async function send(path, options) {
  let response;
  try {
    response = await fetch(`/api${path}`, options);
  } catch {
    throw new Error("The connection was lost. Please try again.");
  }
  const body = response.status === 204 ? {} : await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.message ?? "Something went wrong. Please try again.");
  }
  return body;
}

/** Approved photos. They are plain files, so they show even while the server sleeps. */
export function useGallery() {
  return useQuery({
    queryKey: GALLERY,
    queryFn: async () => {
      const response = await fetch("/photos/gallery.json", {
        cache: "no-cache", // always check for changes, so a deleted photo is gone
      });
      if (response.status === 404) return []; // no photo has been approved yet
      if (!response.ok) throw new Error("The photos could not be loaded.");
      return (await response.json()).photos;
    },
    staleTime: 60_000,
  });
}

export function useSharePhoto(trailId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (form) => {
      await wakeServer(queryClient);
      return send(`/trails/${trailId}/photos/`, { method: "POST", body: form });
    },
  });
}

export function useVote() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ sightingId, agrees }) => {
      await wakeServer(queryClient);
      return send(`/sightings/${sightingId}/votes/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agrees }),
      });
    },
    // The server replies with the new verdict, so show it without loading again.
    onSuccess: (result, { sightingId }) =>
      queryClient.setQueryData(GALLERY, (photos) =>
        photos?.map((photo) => ({
          ...photo,
          plants: photo.plants.map((plant) =>
            plant.id === sightingId ? { ...plant, ...result } : plant,
          ),
        })),
      ),
  });
}

export function useMyPhoto(id, key) {
  const queryClient = useQueryClient();
  return useQuery({
    queryKey: ["my-photo", id],
    queryFn: async () => {
      await wakeServer(queryClient);
      return send(`/photos/${id}/`, { headers: { "X-Delete-Key": key } });
    },
    retry: false,
  });
}

export function useDeletePhoto(id, key) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      await wakeServer(queryClient);
      return send(`/photos/${id}/`, {
        method: "DELETE",
        headers: { "X-Delete-Key": key },
      });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: GALLERY }),
  });
}
