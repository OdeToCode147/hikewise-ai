import { useEffect, useRef, useState } from "react";

import { formatDate } from "../format.js";
import { useVote } from "../photoApi.js";
import PlantName, { PlantCredit } from "./PlantName.jsx";
import SharePhoto from "./SharePhoto.jsx";

const KINDS = [
  ["threatened", "Threatened plants"],
  ["native", "Native plants"],
  ["introduced", "Introduced plants"],
];

function describe(photo) {
  const plant = photo.plants[0];
  return photo.caption || plant?.common_name || plant?.name || "Photo from this walk";
}

function Votes({ plant }) {
  const vote = useVote();
  const choices = [
    [true, "Yes"],
    [false, "No"],
  ];
  return (
    <p className="votes">
      Is this right?{" "}
      {choices.map(([agrees, label]) => (
        <button
          key={label}
          aria-pressed={vote.isSuccess && vote.variables.agrees === agrees}
          disabled={vote.isPending}
          onClick={() => vote.mutate({ sightingId: plant.id, agrees })}
        >
          {label}
        </button>
      ))}{" "}
      <span role="status">
        {vote.isPending && "Saving…"}
        {vote.isError && vote.error.message}
        {(vote.isIdle || vote.isSuccess) &&
          (plant.votes === 1 ? "1 vote" : `${plant.votes} votes`)}
      </span>
    </p>
  );
}

function PhotoDialog({ photo, onClose }) {
  const dialog = useRef(null);
  useEffect(() => {
    dialog.current.showModal();
  }, []);

  return (
    <dialog
      ref={dialog}
      className="photo-dialog"
      aria-label={describe(photo)}
      onClose={onClose}
      // The content covers the whole dialog, so a click on the dialog itself is outside.
      onClick={(event) => {
        if (event.target === dialog.current) dialog.current.close();
      }}
    >
      <div>
        <button className="link" onClick={() => dialog.current.close()}>
          Close
        </button>
        <img src={photo.image} alt={describe(photo)} />
        {photo.caption && <p>{photo.caption}</p>}
        <p className="small">
          {photo.contributor || "Anonymous"}
          {photo.taken_on && `, ${formatDate(photo.taken_on)}`}
          {photo.section && `, section ${photo.section}`}. CC BY 4.0.
        </p>
        {photo.location_hidden && (
          <p className="check-first">
            This may be a rare plant, so its exact place is not shown.
          </p>
        )}
        {photo.plants.map((plant) => (
          <PlantName key={plant.id} plant={plant}>
            <Votes plant={plant} />
          </PlantName>
        ))}
        {photo.plants.length > 0 && <PlantCredit />}
      </div>
    </dialog>
  );
}

export default function PhotoGallery({ trail, photos, openId, onOpen }) {
  const [section, setSection] = useState("");
  const [kind, setKind] = useState("");

  const all = photos.data ?? [];
  const sections = [...new Set(all.map((photo) => photo.section).filter(Boolean))].sort(
    (a, b) => a - b,
  );
  const shown = all.filter(
    (photo) =>
      (!section || photo.section === Number(section)) &&
      (!kind || photo.plants[0]?.official?.status === kind),
  );
  const open = all.find((photo) => photo.id === openId);

  return (
    <section>
      <h2>Community photos</h2>
      {photos.isError && <p className="note">The photos could not be loaded just now.</p>}
      {photos.isSuccess && all.length === 0 && <p>No photos of this walk yet.</p>}

      {all.length > 0 && (
        <>
          <div className="photo-filters">
            {sections.length > 1 && (
              <label>
                Section
                <select
                  value={section}
                  onChange={(event) => setSection(event.target.value)}
                >
                  <option value="">Whole walk</option>
                  {sections.map((number) => (
                    <option key={number} value={number}>
                      Section {number}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Show
              <select value={kind} onChange={(event) => setKind(event.target.value)}>
                <option value="">All photos</option>
                {KINDS.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {sections.length > 1 && (
            <p className="small">Each section is about 1 km of the mapped track.</p>
          )}
          {shown.length === 0 && <p>No photos match.</p>}
          <ul className="photos">
            {shown.map((photo) => (
              <li key={photo.id}>
                <button onClick={() => onOpen(photo.id)}>
                  <img src={photo.image} alt="" loading="lazy" />
                  <span>{describe(photo)}</span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}

      <details className="share-box">
        <summary>Share a photo of this walk</summary>
        <SharePhoto trail={trail} />
      </details>

      {open && <PhotoDialog key={open.id} photo={open} onClose={() => onOpen(null)} />}
    </section>
  );
}
