import { useState } from "react";
import { useLocation, useParams } from "react-router";

import PlantName, { PlantCredit } from "../components/PlantName.jsx";
import { useDeletePhoto, useMyPhoto } from "../photoApi.js";

const STATUS = {
  waiting: "It is waiting for a person to check it. Only you can see it.",
  approved: "It has been approved, and everyone can see it.",
  rejected: "It was not approved, so nobody else can see it.",
};

/** The private page for one photo. Browsers never send the part of a link after #,
 * so the key stays out of server logs. */
export default function MyPhotoPage() {
  const { id } = useParams();
  const key = useLocation().hash.slice(1);
  const photo = useMyPhoto(id, key);
  const remove = useDeletePhoto(id, key);
  const [sure, setSure] = useState(false);

  return (
    <main className="page">
      <section>
        <h1>Your photo</h1>
        {photo.isPending && <p>Looking it up. The server may take a minute to wake.</p>}
        {photo.isError && (
          <p>
            This photo was not found. It may have been deleted, or the link may be
            incomplete.
          </p>
        )}
        {remove.isSuccess && <p role="status">Your photo has been deleted.</p>}
        {photo.data && !remove.isSuccess && (
          <>
            <p>
              You shared this photo for {photo.data.trail}. {STATUS[photo.data.status]}
            </p>
            {photo.data.plants.map((plant) => (
              <PlantName key={plant.id} plant={plant} />
            ))}
            {photo.data.plants.length > 0 && <PlantCredit />}
            {sure ? (
              <p>
                Delete it for good?{" "}
                <button
                  className="link"
                  disabled={remove.isPending}
                  onClick={() => remove.mutate()}
                >
                  Yes, delete it
                </button>{" "}
                <button className="link" onClick={() => setSure(false)}>
                  Keep it
                </button>
              </p>
            ) : (
              <p>
                <button className="link" onClick={() => setSure(true)}>
                  Delete this photo
                </button>
              </p>
            )}
            {remove.isError && <p className="problem">{remove.error.message}</p>}
          </>
        )}
      </section>
    </main>
  );
}
