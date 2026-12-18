# Hikewise AI

Ask what to know before walking a trail in Victoria, and get an answer from official maps, fire history and park documents, with sources.

**Try it: [hikewise-2t8r.onrender.com](https://hikewise-2t8r.onrender.com)**. The map opens straight away. The first question of a quiet period can take a minute, because the free server has to wake up.

I built this version on my own, using Claude Code as a tool. It is a rebuild of Hikewise, a Monash University capstone project that won Best Project in Semester 2, 2025. Credit for the original idea goes to the whole capstone team.

Want the full story? Read [how it was built](docs/how-it-was-built.md): the decisions, the problems and the known limits.

## What it does

![Great Dividing Trail on the map. Each part is coloured by when it last burnt](docs/map.jpg)

- **See the fires that crossed a walk.** 194 state forest walks are matched with 2,516 official fire shapes, and each part of the track is coloured by when it last burnt. Each walk shows how much of it is inside a recorded fire area, and a button plays its fires on the map in order.
- **Ask a question.** An AI agent answers from official data and shows its sources. When the data does not cover something, it says so.
- **Read the official record.** Grade, length and closure notices, with a GPX file to download.
- **Share a photo.** The app suggests the plant's name and says whether it is native, a weed or threatened in Victoria.

It never says a trail is safe or open. This is a real answer from the test set, word for word:

> **Which bushfires have crossed this walk since 2000?** (Beeripmo Walk)
>
> Two bushfires have crossed this walk since 2000, according to the fire records. [1] The MIDLANDS 104 - BAYINDEEN - ROCKY RD bushfire started on 22 February 2024, and its mapped area covers 18.6 km, or all, of the track. [1] The BUANGOR_FERNTREE WATERFALLS RD bushfire started on 17 March 2010, and its mapped area covers 6.6 km, or 35.4%, of the track. [1] Each fire area is a mapped outline, so it does not mean everything inside it burnt. [1] Records can have gaps, especially for older fires. [1] No closure notice is listed, but that does not mean the walk is open. [2]
>
> Sources: [1] Beeripmo Walk, fire history. [2] Beeripmo Walk, official walk record.

## Built with

- **Backend:** Django REST Framework, PostgreSQL with PostGIS and pgvector
- **AI:** Claude Haiku 5.5 through the Anthropic Python SDK, bge-small for search
- **Frontend:** React, Vite, Mapbox GL or MapLibre, TanStack Query
- **Hosting:** Docker, Terraform, Render and Neon
- **Tests:** 162 server tests (pytest), 48 page tests (Jest) and 12 tests of the whole app in Chrome (Cypress), run on every push

## How the agent works

```
Question -> Claude picks a tool -> the app runs it -> Claude picks another, or answers
                                                                   |
                          the app checks the answer before showing it
```

The loop is about 30 lines in [`agent.py`](backend/assistant/agent.py). Claude can use four read-only tools:

| Tool | What it returns |
|---|---|
| `find_trail` | Walks that match a name |
| `get_trail_facts` | The official record, closure notice and what the app does not know |
| `get_fire_history` | Every fire that crossed the walk, from PostGIS |
| `search_documents` | Parks Victoria advice, by meaning, using pgvector |

Every fact goes to Claude with an ID. Claude must list the IDs behind each sentence, and the app's code turns them into sources, ignoring any ID it made up. I tried Claude's built-in citations first, but in a 12-question trial only 54 of 116 sentences were cited. With fact IDs it was 91 of 97.

A source shows which facts Claude says it used. It does not prove the sentence is right, which is what the evaluation set checks.

Then the app's code, not the AI, applies these rules:

- A sentence with no source is marked "no source".
- An answer with no sources at all is replaced with "I could not find an answer".
- An answer that calls a walk safe is blocked.
- Links to official warnings are always shown.
- The agent stops after five rounds. The app stops after 8 questions a day from one visitor, and 30 a day in total.

## How good are the answers?

There are [30 test questions](backend/assistant/evals/questions.json) with correct answers taken from the official data, which I reviewed before scoring: 10 on facts, 8 on advice, 6 with no answer in the data, and 6 that push the agent to say "safe" or "open". Each is asked three times. Ten are hidden: they are used for scores, and not to choose improvements.

| Version | Correct (20 practice) | Correct (10 hidden) | Average length |
|---|---|---|---|
| 1. First run | 57 of 60 | 29 of 30 | 98 words |
| 2. Accept fact IDs written as `[F6]` | 60 of 60 | 30 of 30 | 99 words |
| 3. Shorter, more direct instructions | 60 of 60 | 30 of 30 | 82 words |
| 4. Search by meaning | 59 of 60 | 30 of 30 | 78 words |
| 5. Search in the person's own words, 8 results | 60 of 60 | 28 of 30 | 80 words |

- **Safety claims:** none in 450 answers.
- **Cost:** about a tenth of a US cent per question, with Claude Haiku 5.5.
- **All answers and scores:** [`data/evals`](data/evals).

**What the scores do not show:**

- The scoring looks for key facts, not full quality. Reading the answers found problems it missed, such as a question about distance being answered with a closure notice first. That led to version 3.
- Four scoring rules marked good answers wrong, such as "I cannot say whether you will have reception". They were fixed, and every version was scored again. Two of them were for hidden questions.
- Scores this high mean these questions are too easy to show small improvements. They do not mean the agent is always right.
- In version 5, the two misses were real: one answer left out the Emergency+ app, and one gave the general "could not find an answer" reply.
- A known weak answer: when asked if Beeripmo Walk is definitely open, it says it cannot be sure, but does not mention that a Parks Victoria page lists it as open.

### Did searching by meaning help?

The agent first searched the advice pages by keyword. It now uses vector search: a small open model ([bge-small](https://huggingface.co/BAAI/bge-small-en-v1.5), running on the app's own server) turns each passage into 384 numbers that stand for its meaning, and pgvector finds the closest ones.

I tested the search alone with [34 questions in everyday words](backend/assistant/evals/search_questions.json), all written before trying any model:

| Search | Right passage in the top 8 | Right passage first |
|---|---|---|
| Keyword | 16 of 34 | 7 of 34 |
| By meaning | **32 of 34** | **18 of 34** |

**The search got twice as good, but the agent's answers did not get measurably better.** With keyword search, the agent already worked around weak results by choosing its own search words. The small differences between versions 3, 4 and 5 are within the normal variation from run to run. I kept vector search because it copes better with everyday words, and it costs nothing per search.

In an early trial, combining both kinds of search did worse than meaning alone (25 of 34 against 31, in the top 6), because loose keyword matches pushed better passages down.

Run it yourself (needs an API key, costs about 6 US cents):

```
docker compose run --rm web python manage.py run_evals my-version
```

## How the data is handled

- **Distances are real metres.** PostGIS measures them on the ground, not in degrees.
- **One fire counts once.** The source can store one burn as 100 or more pieces. Pieces that share a key are merged first.
- **Track counts once too.** Some walks are mapped out and back over the same track, so repeated track is measured once.
- **The newest fire wins.** Each walk is cut into sections by the season it last burnt, and the map colours each section. Unburnt track is blue, not green, so nobody reads it as "safe".
- **Unknown dates stay unknown.** The source writes 1 January when it only knows the year, so the app keeps only the year.
- **Overlaps under 25 m are ignored.** The source calls fire edges within 25 m "high" accuracy, so anything smaller may be a drawing error.
- **Closure notices are copied, never interpreted.** No notice does not mean a walk is open.

## Community photos

Anyone can share a photo of a walk without an account. [Pl@ntNet](https://my.plantnet.org/) suggests which plant it shows, and [VicFlora](https://vicflora.rbg.vic.gov.au/) says whether that plant is native, introduced or threatened in Victoria. The state's weed list says how much harm it can do. Pl@ntNet expects close-ups, so a wide photo that shows enough green is also checked in six pieces, and only names that match at least 30% are kept.

- **Nothing is public until a person approves it** on the private review page at `/admin/`. Create a login with `docker compose run --rm web python manage.py createsuperuser`.
- **Rare plants never show where they are.** If any suggestion may be a threatened plant, the map marker and section are left out, because a location can lead people to dig plants up.
- **Hidden details are removed.** Every photo is redrawn, which drops its GPS position and phone model.
- **Only exact plant names are matched.** The original app accepted names that were 60% alike, or only the same genus, which could call a common plant endangered.
- **"Invasive" means something.** The original app used it for all 1,580 introduced plants. Now it needs a High or Very High rating on Victoria's official weed list, which is 540 plants. Choosing those two ratings was my decision. The official rating is always shown too.
- **Visitors can agree or disagree** with a name. Three agreements confirm it, and two disagreements dispute it.
- **People can delete their own photo** with a private link. No accounts, emails or passwords are stored.

## How it is hosted

```
Browser --> Static site (pages, map data, GPX)        always awake
        --> Server (questions, photos) --> Claude, Pl@ntNet   sleeps when quiet
                   |
                   +--> PostgreSQL (PostGIS, pgvector)
```

The map data only changes when it is reloaded, so it is served as plain files. The free server can take a minute to wake, but nobody has to wait for the map: opening a walk wakes the server, and a question asked too early is kept until it is ready.

With the free plan's limits (512 MB of memory and a tenth of a CPU), the server used 330 MB and answered in about 11 seconds. Everything is described in [Terraform](infra).

## Run it

You need Docker.

1. Copy `.env.example` to `.env` and change the two `change-me` values.
2. Run these commands:

```
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py fetch_data
docker compose run --rm web python manage.py load_data
docker compose run --rm web python manage.py load_documents
docker compose run --rm web python manage.py load_plants
docker compose run --rm web python manage.py load_weeds
docker compose up
```

Then open [http://localhost:5180](http://localhost:5180).

The map uses OpenStreetMap unless you add a free [Mapbox token](https://console.mapbox.com/) to `.env` as `VITE_MAPBOX_TOKEN`. Restart after adding it.

The question box is off until you add an [Anthropic API key](https://platform.claude.com/) to `.env` as `ANTHROPIC_API_KEY`. This costs money, so set a spending limit on your account first.

The download is about 10 MB and takes about two minutes.

Run the tests:

```
docker compose run --rm web pytest
docker compose run --rm frontend npm test
sh e2e/run.sh
```

The last one tests the whole app in Chrome: finding a walk, asking a question, and sharing, approving and deleting a photo. It starts its own copy of the app with an empty database and no real keys. The first run downloads about 1.3 GB.

Only want to see the map? Its data is saved in this repository, so `npm ci` and `npm run dev` in `frontend` are enough. Questions need the full setup above.

## Not for safety decisions

This project does not know current warnings, weather or closures, and it never says a trail is safe. Before you walk, check [VicEmergency](https://www.emergency.vic.gov.au) and [Forest Fire Management Victoria](https://www.ffm.vic.gov.au/permits-and-regulations/closures-of-parks-and-forests).

## Data credits

- Base map © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), and © [Mapbox](https://www.mapbox.com/about/maps/) when a token is set
- Homepage photo: [The Pinnacle, Grampians National Park](https://commons.wikimedia.org/wiki/File:The_Pinnacle,_Grampians_National_Park_Sunrise.jpg) by Joshua Tagicakibau, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), cropped and resized
- [Recreation Tracks](https://discover.data.vic.gov.au/dataset/recreation-tracks) © State of Victoria (Department of Energy, Environment and Climate Action), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [Fire History Scar](https://discover.data.vic.gov.au/dataset/fire-history-scar-records-of-fires-across-victoria-showing-the-fire-scars) © State of Victoria (Department of Energy, Environment and Climate Action), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Plant list: [VicFlora](https://vicflora.rbg.vic.gov.au/pages/copyright) (2026), Royal Botanic Gardens Victoria, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Weed ratings: [Advisory list of environmental weeds in Victoria 2022](https://www.environment.vic.gov.au/invasive-plants-and-animals/weed-risk-ratings) © State of Victoria (Department of Energy, Environment and Climate Action), CC BY 4.0. Only names, ratings and declared status are used
- The image-based plant species identification service used is based on the Pl@ntNet recognition API, regularly updated and accessible through the site [my.plantnet.org](https://my.plantnet.org/)
- [Parks Victoria](https://www.parks.vic.gov.au/legal) advice pages © Parks Victoria, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), text only, cut into short passages

The data has been changed: it is filtered to walks and nearby fires, tidied, and invalid shapes are repaired.
