# How Hikewise AI was built

The [README](../README.md) explains what the project does and how to run it. This page records what went into it: the decisions, the reasons, what went wrong and what is still weak.

**Contents**

1. [Where it started](#1-where-it-started)
2. [The rules that shaped everything](#2-the-rules-that-shaped-everything)
3. [How the parts fit together](#3-how-the-parts-fit-together)
4. [The data](#4-the-data)
5. [The map](#5-the-map)
6. [The AI agent](#6-the-ai-agent)
7. [Testing the agent](#7-testing-the-agent)
8. [Community photos](#8-community-photos)
9. [Hosting](#9-hosting)
10. [Privacy and security](#10-privacy-and-security)
11. [Problems and fixes](#11-problems-and-fixes)
12. [What it costs](#12-what-it-costs)
13. [Known limits](#13-known-limits)
14. [Where to find things in the code](#14-where-to-find-things-in-the-code)

## 1. Where it started

Hikewise began as a Monash University team capstone in 2025. This version was rebuilt from an empty repository in December 2026. The old code was read for ideas, and none of it was copied across as it was. The code was written with AI help (Claude Code), with a person making the product decisions and checking the correct answers in the test set.

**Kept from the original**

- The main idea: show which fires crossed a walk, and when.
- Tracks coloured by how long ago they burnt.
- Community photos with plant names, review by visitors, and official plant status.
- The colour checks that decide whether a photo shows enough plants.

**Changed, and why**

| Original | Problem | Now |
|---|---|---|
| A safety rating for each trail | Fire age cannot tell you if a trail is safe | Facts only, never a rating |
| Trail status guessed from fire age | Not official | The official notice, copied as it is |
| Recovery percentages | No source could be found | Removed |
| One database table per fire year | Hard to query | One table with a spatial index |
| Length worked out as degrees × 111 | Wrong away from the equator | PostGIS measures real metres |
| Trail files from a commercial site | Terms did not allow reuse | Open government data |
| Every introduced plant called "invasive" | Covered 1,580 plants, many harmless | Needs a High or Very High official weed rating: 540 plants |
| Plant names matched if 60% alike | Could call a common plant endangered | Exact names only |

## 2. The rules that shaped everything

1. Every fact in an answer has a source.
2. If the data does not cover the question, the app says so.
3. It never says a trail is safe or open.

Some product decisions follow from these:

- **Old closure notices:** all 25 "full closure" notices in the data had an end date that had already passed. The app says both things, that the notice is still listed and that its date has passed, and does not guess which is right.
- **Sentences with no source** are shown but marked.
- **Unburnt track is blue, not green,** because green looks like "safe to go".
- **Budget:** as close to free as possible.

## 3. How the parts fit together

```mermaid
flowchart LR
  B[Browser] --> S[Static site: pages, map data, GPX]
  B -->|/api| D[Django server]
  B -->|/photos| P[Public photo store]
  D --> DB[(PostgreSQL: PostGIS + pgvector)]
  D --> C[Claude API]
  D --> N[Pl@ntNet API]
  D --> W[Private photo store]
  W -->|approved by a person| P
```

| Part | Choice | Why |
|---|---|---|
| Server | Django REST Framework | Known from the original, with geographic support and a ready-made review page |
| Database | PostgreSQL with PostGIS and pgvector | Maps, facts and search by meaning in one place |
| Pages | React and Vite | Create React App, used before, is no longer maintained |
| Map | Mapbox, or MapLibre without a token | Anyone can run the project without an account |
| AI | Claude Haiku 5.5 | Cheap, and it scored well enough on our own tests |
| Hosting | Render and Neon, described in Terraform | Free |

**The most useful design choice:** the map data only changes when it is reloaded, so it is saved as plain files on a site that never sleeps. The free server sleeps when it is quiet, but only questions, sharing and voting wait for it.

## 4. The data

| Data | Used for | Amount |
|---|---|---|
| Recreation Tracks (State of Victoria) | Walks, grades, descriptions, closure notices | 194 walks |
| Fire History Scar (State of Victoria) | Fires that crossed each walk | 2,516 fire shapes |
| Parks Victoria pages | Advice the agent can search | 46 passages |
| VicFlora | Official plant names and status | 5,735 plants, 8,002 names |
| Victoria's 2022 weed list | How harmful a weed is | 1,612 plants rated |

All of it is CC BY 4.0. Full credits are in the [README](../README.md#data-credits).

**Steps:** download and keep a dated copy, check it looks right, load it, then work out which fires cross which walks. Every step can be run again safely.

**Problems in the data, and what the code does**

- One burn can be stored as 100 or more pieces. Pieces with the same key are joined before counting.
- 1 January means "only the year is known", so only the year is kept.
- Some walks are drawn out and back over the same track. It is measured once.
- Overlaps under 25 m are ignored, because that is within the source's own drawing error.
- A walk that disappears from the source is kept and flagged, because some walks are moving to another land manager.

## 5. The map

- Each walk is cut into parts by the season it last burnt. The newest fire wins.
- Fire shapes are simplified for drawing only. All measurements use the full shapes.
- Walks can be searched and filtered, and downloaded as GPX files. The homepage search suggests walks while you type. It works with only a keyboard, and needs no server, because the list of walks is already on the page.
- Opening a walk draws its line in the fire colours while a number counts up to the share inside a recorded fire area. The browser works out this share from the simplified lines. It was compared with PostGIS for all 194 walks, and the largest gap was about one percentage point. Distances from those lines were up to 29% out on a short walk, so only percentages are shown there.
- "Play the fires in order" steps through the fires on the map, oldest first.
- All movement is written in CSS or a few lines of our own code, with no animation library. None of it runs when a device asks for less motion.

## 6. The AI agent

The agent is a loop of about 30 lines in [`agent.py`](../backend/assistant/agent.py). It was written by hand, not with a framework, so that every step can be read and explained.

1. The question goes to Claude with a list of four read-only tools.
2. Claude asks for a tool, our code runs it, and the result goes back.
3. This repeats, for five rounds at most, until Claude answers.
4. Our code checks the answer before anyone sees it.

**Why fact IDs?** Every fact is sent with an ID such as `F3`, and Claude lists the IDs behind each sentence. Claude's built-in citations were tried first. In a 12-question trial they covered 54 of 116 sentences. With fact IDs it was 91 of 97.

**Why check in code, when the instructions already say so?** An instruction is a request. Code is a guarantee. The code ignores fact IDs that do not exist, marks sentences with no source, replaces answers with no sources at all, and blocks answers that match our patterns for calling a walk safe.

**Why search by meaning?** People do not use the same words as official pages. Each passage is turned into 384 numbers by a small open model on our own server, and pgvector finds the closest ones. This costs nothing per search.

## 7. Testing the agent

There are 30 questions with answers checked by hand. Each is asked three times, and 10 are kept hidden so that improvements are not chosen to suit them. The [README](../README.md#how-good-are-the-answers) has every score.

What we learned:

- **Reading answers found problems that scores missed.** One answer about distance began with a closure notice. It scored as correct.
- **Some "wrong" answers were scoring mistakes.** Four rules were too strict. They were fixed, and every version was scored again.
- **A better part does not always make a better whole.** Search by meaning found the right passage for 32 of 34 questions, against 16 for keywords. The agent's answers did not get measurably better, because it already worked around weak results.

## 8. Community photos

**What happens to a photo**

1. The server draws a fresh copy of it, which removes its hidden GPS position and phone model.
2. If a location was shared, the photo must be within 1 km of the walk. It gets a section number, where each section is about 1 km.
3. Pl@ntNet suggests a plant name, and VicFlora and the weed list say what that plant means in Victoria.
4. The photo waits in private storage until a person approves it.
5. Once approved, it is copied to public storage and added to the gallery file that the site reads.

**Rare plants:** if any suggestion may be a threatened plant, the marker and section are left out, because a location can help people dig plants up.

**Naming plants in wide photos**

Pl@ntNet expects a close-up. The first version of this rebuild sent the whole photo, and missed plants that the original Hikewise had named. The original cut wide photos into pieces, so three ways of cutting were compared on 13 unclear photos whose plants were already confirmed by people on iNaturalist. Only matches of 30% or more were counted.

| Method | Photos with the right plant named | Photos with a wrong plant named |
|---|---|---|
| Plain grid of six pieces | 5 | 5 |
| Original Hikewise method | 4 | 0 |
| **Both: original colour checks, then the grid** | 4 | 1 |

The combination is used because it also named the plant in a real track photo that the original pieces missed. This was a small test, and the rules were chosen using the same photos, so it is a good sign and not proof.

**Section numbers** follow the walk from where its official line begins. A walk is stored as pieces in any order, so the code goes on to the nearest piece each time. Before this, two spots less than a metre apart could be in sections 10 and 19. Sections with a leap of more than 100 m inside them fell from 62 to 29 across all walks. The rest are walks with side tracks or real gaps.

## 9. Hosting

- **Static site:** Render, never sleeps.
- **Server:** Render's free plan, 512 MB of memory. It used 360 MB in a test with the search model loaded and three photos arriving at once.
- **Database and photos:** Neon's free plan, in Singapore.
- **Every push** runs the tests on GitHub. The server and site update only if they pass.
- **Terraform** describes the setup. Two things it could not do are written down in [`infra`](../infra/README.md): creating Neon's photo storage, and changing a free Render server after it is made.

## 10. Privacy and security

- No visitor accounts, emails or passwords. Someone who shares a photo gets a private link to delete it, and only a scrambled copy of its key is stored.
- Votes store a scrambled code in place of an internet address.
- Keys are kept out of the repository, and changes are scanned for them before each push.
- Errors from Pl@ntNet are never logged in full, because the address contains the key.
- There are daily limits on questions, photos and votes for each visitor, and on questions and photos in total. A determined person can get around the visitor limits. The total limits are what protect the bill.
- The agent's tools can only read. Text from documents is treated as information, not instructions.

## 11. Problems and fixes

| Problem | Cause | Fix |
|---|---|---|
| Good answers were thrown away | Claude sometimes wrote `[F6]`, not `F6` | Accept both |
| A walk appeared twice in results | Grouping in a database query | Use a subquery |
| Track length was too long | Out-and-back track counted twice | Join repeated track before measuring |
| The visitor limit did nothing on the live site | The host sends a chain of addresses that keeps changing | Use the visitor's own address from the chain |
| Tests wrote into the real photo folder | Django picks a photo field's storage once, at the start | Swap the storage inside each test |
| No plants were ever "invasive" | VicFlora does not use that label | Use the official weed list |
| Live settings could not be changed | Render's Terraform tool sends a paid-only setting | Put new settings in an environment group |
| Wide photos got no plant name | Pl@ntNet expects close-ups | Check the photo in pieces |
| Section numbers jumped along a walk | Pieces were numbered in the order they were stored | Number them in walking order |

The last three were found by the browser tests, which run the whole app in Chrome:

| Problem | Cause | Fix |
|---|---|---|
| Fast typing in the search box lost letters | The box waited for the address bar to update | The browser keeps the typed text itself |
| A deleted photo could stay in the gallery for up to a minute | The browser reused its saved copy of the list | Always check for a newer list |
| A blank space where the map should be | Some browsers cannot draw 3D graphics | Say so, and keep the rest working |

## 12. What it costs

Hosting, database, maps and plant names use free plans. The only paid part is Claude, at about a tenth of a US cent per question. Building and testing the agent used about US$0.60. A limit of 30 questions a day keeps the live cost very low.

## 13. Known limits

- It covers 194 state forest walks, and not the famous national park walks.
- It has no live warnings or weather, and it says so.
- The 30 test questions are too easy to show small improvements.
- A source shows which fact the AI says it used. It does not prove the sentence is right.
- The first question after a quiet period can take a minute, while the free server wakes up.
- Plant names are suggestions and can be wrong, even after a person approves the photo.
- There is no alert when a new photo is waiting for review.

## 14. Where to find things in the code

| Folder | What it holds |
|---|---|
| [`backend/trails`](../backend/trails) | Walks, fires, overlaps and map data |
| [`backend/assistant`](../backend/assistant) | The agent, its tools, search and the test questions |
| [`backend/community`](../backend/community) | Photos, plants, weeds, votes and the review page |
| [`frontend/src`](../frontend/src) | Pages and the map |
| [`e2e`](../e2e) | Browser tests, with their own copy of the app |
| [`infra`](../infra) | Hosting, in Terraform |
| [`data`](../data) | Dated copies of the source data, and every test answer |
