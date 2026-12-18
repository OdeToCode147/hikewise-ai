import { useEffect, useState } from "react";
import { Link } from "react-router";

import { useAssistant } from "../api.js";
import { useSharePhoto } from "../photoApi.js";
import { isoDay, readDetails, shrink } from "../photoFile.js";
import PlantName, { PlantCredit } from "./PlantName.jsx";

const NO_DETAILS = { location: null, takenOn: "" };

function Result({ photo, onAgain }) {
  return (
    <div className="share-result" role="status">
      <h3>Thank you. Your photo is waiting for review.</h3>
      <p>Only you can see it until a person has checked it.</p>
      {photo.plants.map((plant) => (
        <PlantName key={plant.id} plant={plant} />
      ))}
      {photo.plants.length === 0 && (
        <p>
          {photo.identified
            ? "No plant was recognised. A close photo of one flower or leaf works best."
            : "The plant could not be named just now. Your photo is safely saved."}
        </p>
      )}
      {photo.location_hidden && (
        <p className="check-first">
          This may be a rare plant, so the exact place will never be shown. Please do not
          share the place elsewhere.
        </p>
      )}
      <p>
        <Link to={`/photo/${photo.id}#${photo.delete_key}`}>
          Check or delete your photo
        </Link>
        . Save this link, because we cannot send it again.
      </p>
      {photo.plants.length > 0 && <PlantCredit />}
      <button className="link" onClick={onAgain}>
        Share another photo
      </button>
    </div>
  );
}

export default function SharePhoto({ trail }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [details, setDetails] = useState(NO_DETAILS);
  const [sharesPlace, setSharesPlace] = useState(true);
  const [problem, setProblem] = useState(null);
  const server = useAssistant();
  const share = useSharePhoto(trail.id);

  useEffect(() => {
    if (!file) return undefined;
    const address = URL.createObjectURL(file);
    setPreview(address);
    return () => URL.revokeObjectURL(address); // gives the memory back
  }, [file]);

  async function choose(chosen) {
    if (!chosen) return;
    setProblem(null);
    setFile(chosen);
    setDetails(await readDetails(chosen));
  }

  function findMe() {
    setProblem(null);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) =>
        setDetails((current) => ({
          ...current,
          location: { latitude: coords.latitude, longitude: coords.longitude },
        })),
      () => setProblem("Your location is not available. You can share without it."),
      { enableHighAccuracy: true, timeout: 15000 },
    );
  }

  async function submit(event) {
    event.preventDefault();
    setProblem(null);
    const fields = new FormData(event.currentTarget);
    const form = new FormData();
    try {
      form.set("image", await shrink(file), "photo.jpg");
    } catch {
      setProblem("This file is not a photo we can read. Please use a JPEG or PNG.");
      return;
    }
    for (const name of ["caption", "contributor", "taken_on"]) {
      if (fields.get(name)) form.set(name, fields.get(name));
    }
    if (details.location && sharesPlace) {
      form.set("latitude", details.location.latitude);
      form.set("longitude", details.location.longitude);
    }
    form.set("agreed", "true");
    share.mutate(form);
  }

  function startAgain() {
    share.reset();
    setFile(null);
    setDetails(NO_DETAILS);
  }

  if (share.data) return <Result photo={share.data} onAgain={startAgain} />;

  return (
    <form className="share" onSubmit={submit}>
      <label>
        Choose a photo
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={(event) => choose(event.target.files[0])}
        />
      </label>
      <p className="small">
        To name a plant, fill the photo with one plant. Flowers work best, then leaves.
      </p>

      {file && (
        <>
          <img className="share-preview" src={preview} alt="Your chosen photo" />
          {details.location ? (
            <label className="tick">
              <input
                type="checkbox"
                checked={sharesPlace}
                onChange={(event) => setSharesPlace(event.target.checked)}
              />
              Share where it was taken. This is hidden if the plant may be rare.
            </label>
          ) : (
            <p>
              This photo does not say where it was taken.{" "}
              <button type="button" className="link" onClick={findMe}>
                I am there now, use my location
              </button>
            </p>
          )}
          <label>
            Date taken (optional)
            <input
              key={details.takenOn}
              type="date"
              name="taken_on"
              defaultValue={details.takenOn}
              max={isoDay(new Date())}
            />
          </label>
          <label>
            Caption (optional)
            <textarea name="caption" rows="2" maxLength="300" />
          </label>
          <label>
            Your name (optional)
            <input name="contributor" maxLength="60" autoComplete="off" />
          </label>
          <label className="tick">
            <input type="checkbox" required />
            <span>
              I took this photo, nobody can be recognised in it, and I agree to share it
              under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
            </span>
          </label>
          <button type="submit" disabled={share.isPending}>
            {share.isPending ? "Sending…" : "Share photo"}
          </button>
        </>
      )}

      <div aria-live="polite">
        {share.isPending && (
          <p className="note">
            {server.isPending
              ? "The server is waking up. This can take a minute."
              : "Sending your photo and looking up the plant."}
          </p>
        )}
        {(problem || share.isError) && (
          <p className="problem">{problem ?? share.error.message}</p>
        )}
      </div>
    </form>
  );
}
