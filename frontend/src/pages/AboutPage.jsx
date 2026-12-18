import { Link } from "react-router";

import Credits from "../components/Credits.jsx";

export default function AboutPage() {
  return (
    <>
      <main className="page">
        <section>
          <h1>About Hikewise</h1>
          <p>
            Hikewise shows the recorded fire history of walks in Victoria’s state
            forests. Pick a walk on the <Link to="/map">map</Link> to see which fires
            crossed it, how much of the track they covered, and what the official record
            says about the walk.
          </p>
        </section>
        <section>
          <h2>Where the facts come from</h2>
          <p>
            Both sets of data are published by the Victorian Government:{" "}
            <a href="https://discover.data.vic.gov.au/dataset/recreation-tracks">
              Recreation Tracks
            </a>{" "}
            for the walks, and{" "}
            <a href="https://discover.data.vic.gov.au/dataset/fire-history-scar-records-of-fires-across-victoria-showing-the-fire-scars">
              Fire History Scar
            </a>{" "}
            for the fires.
          </p>
        </section>
        <section>
          <h2>How fires are matched to walks</h2>
          <p>
            Each walk is laid over each fire area, and the track inside is measured in
            metres. If a fire covers less than 25 metres of track, it is left out,
            because that is within the mapping error.
          </p>
          <p>
            The colours show when each part of a track last burnt. Where fires overlap,
            the newest one is shown. Planned burns count too.
          </p>
        </section>
        <section>
          <h2>How the assistant is tested</h2>
          <p>
            The assistant can only use official records and a few Parks Victoria pages.
            We test it with 30 questions whose answers were checked by hand, asking each
            one three times. In the latest test, 88 of 90 answers had the right facts and
            none called a walk safe.
          </p>
          <p>
            It can still be wrong. Open the sources under each answer to check it. The{" "}
            <a href="https://github.com/OdeToCode147/hikewise-ai#how-good-are-the-answers">
              full scores and known problems
            </a>{" "}
            are published.
          </p>
        </section>
        <section>
          <h2>Community photos</h2>
          <p>
            Anyone can share a photo of a walk. A person checks every photo before others
            can see it. We remove hidden details from the file, such as where it was taken,
            and never show the place if the plant may be rare.
          </p>
          <p>
            The image-based plant species identification service used is based on the
            Pl@ntNet recognition API, regularly updated and accessible through the site{" "}
            <a href="https://my.plantnet.org/">my.plantnet.org</a>. To name a plant, your
            photo is sent to them. Plant facts come from{" "}
            <a href="https://vicflora.rbg.vic.gov.au/">VicFlora</a>, Royal Botanic Gardens
            Victoria, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
          </p>
          <p>
            A plant is called invasive when it is not native and has a high or very high
            rating on{" "}
            <a href="https://www.environment.vic.gov.au/invasive-plants-and-animals/weed-risk-ratings">
              Victoria’s 2022 weed list
            </a>
            , © State of Victoria (DEECA), CC BY 4.0.
          </p>
        </section>
        <section>
          <h2>What to be careful about</h2>
          <p>
            A fire area is an outline. It does not mean everything inside burnt. Old
            records have gaps, and closure notices here can be out of date. Walks in
            national parks are not included yet.
          </p>
        </section>
        <section>
          <h2>Who made it</h2>
          <p>
            This is a solo rebuild of a Monash University capstone project from 2025.
            Credit for the original idea goes to the whole capstone team.
          </p>
        </section>
      </main>
      <Credits />
    </>
  );
}
