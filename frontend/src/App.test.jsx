import { jest } from "@jest/globals";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BrowserRouter } from "react-router";

import App from "./App.jsx";

// Jest has no graphics card, so the map is checked in a real browser instead.
jest.mock("./components/TrailMap.jsx", () => ({
  __esModule: true,
  default: ({ trails, trailFires, selectedFireId }) => (
    <div
      data-testid="map"
      data-trails={trails.length}
      data-fires={trailFires.length}
      data-selected={selectedFireId}
    />
  ),
}));

function walk(id, name, extra = {}) {
  return {
    type: "Feature",
    geometry: { type: "MultiLineString", coordinates: [[[143.2, -37.3], [143.3, -37.4]]] },
    properties: {
      id,
      name,
      grade: "Grade 3",
      stated_distance_km: 21,
      distance_basis: "return",
      closure_status: "",
      last_fire: null,
      start: [143.2, -37.3],
      ...extra,
    },
  };
}

const FIRES = [
  {
    id: "f1",
    name: "BAYINDEEN",
    type: "bushfire",
    season: 2024,
    start_date: "2024-02-22",
    overlap_m: 18600,
    overlap_percent: 100,
    burnt_track: { type: "LineString", coordinates: [[143.2, -37.3], [143.3, -37.4]] },
  },
  {
    id: "f2",
    name: null,
    type: "burn",
    season: 1994,
    start_date: null,
    overlap_m: 250,
    overlap_percent: 1.3,
    burnt_track: { type: "LineString", coordinates: [[143.2, -37.3], [143.2, -37.4]] },
  },
];

const DETAIL = {
  closure: null,
  experience: "Bushwalking experience recommended",
  walk_description: "Rewarding two day walk.",
  source: {
    title: "Recreation Tracks",
    url: "https://example.org",
    fetched_at: "2026-12-18T10:00:00+11:00",
  },
};

let responses;

beforeEach(() => {
  window.history.replaceState(null, "", "/map");
  responses = {
    "/data/trails.json": {
      type: "FeatureCollection",
      features: [
        walk("2250", "Beeripmo Walk", { last_fire: 2024 }),
        walk("2122", "Grevillea Walk", { closure_status: "FULL CLOSURE" }),
      ],
    },
    "/api/assistant/": { available: true },
    "/photos/gallery.json": { photos: [] },
    "/data/sections.json": { type: "FeatureCollection", features: [] },
    "/data/fires.json": { type: "FeatureCollection", features: [] },
    "/data/trails/2250/fires.json": { fires: FIRES },
    "/data/trails/2250/detail.json": DETAIL,
    "/data/trails/2122/fires.json": { fires: [] },
  };
  global.fetch = jest.fn(async (path) => ({
    ok: path in responses,
    status: path in responses ? 200 : 500,
    json: async () => responses[path],
  }));
});

function renderApp() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>,
  );
}

async function openWalk(name) {
  await userEvent.click(await screen.findByRole("button", { name: new RegExp(name) }));
}

test("search narrows the list of walks", async () => {
  renderApp();
  await userEvent.type(await screen.findByLabelText("Find a walk"), "beer");

  expect(screen.getByRole("button", { name: /Beeripmo/ })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /Grevillea/ })).not.toBeInTheDocument();
});

test("clearing the filters also empties the search box", async () => {
  renderApp();
  const box = await screen.findByLabelText("Find a walk");
  await userEvent.type(box, "beer");
  await userEvent.click(screen.getByRole("button", { name: "Clear filters" }));

  expect(box).toHaveValue("");
  expect(screen.getByRole("button", { name: /Grevillea/ })).toBeInTheDocument();
});

test("a search with no match explains what is missing", async () => {
  renderApp();
  await userEvent.type(await screen.findByLabelText("Find a walk"), "Wilsons");

  expect(screen.getByText(/National park walks are not included/)).toBeInTheDocument();
});

test("choosing a walk lists its fires and sends them to the map", async () => {
  renderApp();
  await openWalk("Beeripmo");

  const newest = await screen.findByRole("button", { name: /2024/ });
  expect(within(newest).getByText("Bushfire")).toBeInTheDocument();
  expect(within(newest).getByText("Started 22 February 2024")).toBeInTheDocument();
  expect(newest).toHaveTextContent("Crossed 18.6 km of the track (100%)");
  expect(screen.getByTestId("map")).toHaveAttribute("data-fires", "2");
  expect(window.location.search).toBe("?walk=2250");
});

test("missing names and dates are stated, not invented", async () => {
  renderApp();
  await openWalk("Beeripmo");

  const oldest = await screen.findByRole("button", { name: /1994/ });
  expect(oldest).toHaveTextContent("No name recorded");
  expect(oldest).toHaveTextContent("Start date not recorded");
});

test("selecting a fire highlights it, and selecting again clears it", async () => {
  renderApp();
  await openWalk("Beeripmo");
  const fire = await screen.findByRole("button", { name: /2024/ });

  await userEvent.click(fire);
  expect(fire).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("map")).toHaveAttribute("data-selected", "f1");

  await userEvent.click(fire);
  expect(fire).toHaveAttribute("aria-pressed", "false");
});

test("no closure notice is never shown as open", async () => {
  renderApp();
  await openWalk("Beeripmo");

  expect(
    await screen.findByText(/That does not mean it is open/),
  ).toBeInTheDocument();
});

test("a walk with no fires warns that records have gaps", async () => {
  renderApp();
  await openWalk("Grevillea");

  expect(await screen.findByText(/Records can have gaps/)).toBeInTheDocument();
});

test("missing details point to the official closures page", async () => {
  renderApp();
  await openWalk("Grevillea");

  expect(
    await screen.findByText(/Details and closure notices are not available/),
  ).toBeInTheDocument();
});

test("a shared link opens the walk directly", async () => {
  window.history.replaceState(null, "", "/map?walk=2250");
  renderApp();

  expect(
    await screen.findByRole("heading", { name: "Beeripmo Walk" }),
  ).toBeInTheDocument();
});

test("a failed load says so and offers a retry", async () => {
  delete responses["/data/trails.json"];
  renderApp();

  expect(await screen.findByRole("alert")).toHaveTextContent("could not be loaded");
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
});

test("filters narrow the list and the map, and can be cleared", async () => {
  renderApp();
  await userEvent.selectOptions(await screen.findByLabelText("Last fire"), "none");

  expect(screen.getByText(/Showing 1 of 2 walks/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Grevillea/ })).toBeInTheDocument();
  expect(await screen.findByTestId("map")).toHaveAttribute("data-trails", "1");
  expect(window.location.search).toBe("?fire=none");

  await userEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  expect(screen.getByText(/Showing 2 of 2 walks/)).toBeInTheDocument();
});

test("the homepage counts walks by last fire and links to them", async () => {
  window.history.replaceState(null, "", "/");
  renderApp();

  await userEvent.click(
    await screen.findByRole("link", { name: /No recorded fire 1 walk/ }),
  );

  expect(window.location.pathname + window.location.search).toBe("/map?fire=none");
  expect(await screen.findByText(/Showing 1 of 2 walks/)).toBeInTheDocument();
});

test("searching from the homepage opens the map with that search", async () => {
  window.history.replaceState(null, "", "/");
  renderApp();

  await userEvent.type(screen.getByLabelText("Find a walk"), "beer{Enter}");

  expect(await screen.findByText(/Showing 1 of 2 walks/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Beeripmo/ })).toBeInTheDocument();
});

test("a walk offers its track as a GPX file", async () => {
  renderApp();
  await openWalk("Beeripmo");

  expect(await screen.findByRole("link", { name: /GPX/ })).toHaveAttribute(
    "href",
    "/data/trails/2250/track.gpx",
  );
});

const QUESTIONS = "/api/trails/2250/questions/";

async function askAboutBeeripmo(question) {
  renderApp();
  await openWalk("Beeripmo");
  await userEvent.type(
    await screen.findByLabelText("Ask about this walk"),
    `${question}{Enter}`,
  );
}

test("an answer links to its sources and marks what has none", async () => {
  responses[QUESTIONS] = {
    outcome: "answered",
    paragraphs: [
      [
        { text: "The walk is 21 km return.", sources: [1] },
        { text: "That is a long way.", sources: [] },
      ],
    ],
    sources: [
      {
        number: 1,
        title: "Official walk record",
        url: "https://example.org/walks",
        quotes: ["Distance: 21 km return"],
      },
    ],
    tools_used: ["get_trail_facts"],
  };
  await askAboutBeeripmo("How long is it?");

  expect(await screen.findByText("The walk is 21 km return.")).not.toHaveClass(
    "unsourced",
  );
  expect(screen.getByRole("link", { name: "Source 1" })).toHaveAttribute(
    "href",
    "#source-1",
  );
  expect(screen.getByText("That is a long way.")).toHaveClass("unsourced");
  expect(screen.getAllByText("no source")).toHaveLength(1);
  expect(screen.getByText("Distance: 21 km return")).toBeInTheDocument();
  expect(screen.getByText("Check before you go:")).toBeInTheDocument();
  expect(global.fetch).toHaveBeenCalledWith(
    QUESTIONS,
    expect.objectContaining({ body: '{"question":"How long is it?"}' }),
  );
});

test("a replaced answer is not marked, and still shows where to check", async () => {
  responses[QUESTIONS] = {
    outcome: "not_found",
    paragraphs: [[{ text: "I could not find an answer.", sources: [] }]],
    sources: [],
    tools_used: [],
  };
  await askAboutBeeripmo("Who won the cricket?");

  expect(await screen.findByText("I could not find an answer.")).toBeInTheDocument();
  expect(screen.queryByText("no source")).not.toBeInTheDocument();
  expect(screen.getByText("Check before you go:")).toBeInTheDocument();
});

test("when the assistant is off, it says the rest still works", async () => {
  responses["/api/assistant/"] = { available: false };
  await askAboutBeeripmo("How long is it?");

  expect(await screen.findByText(/not switched on yet/)).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Fire history" })).toBeInTheDocument();
});

test("a question asked while the server wakes up is kept and then sent", async () => {
  const usual = global.fetch.getMockImplementation();
  let wake;
  const awake = new Promise((resolve) => {
    wake = resolve;
  });
  global.fetch.mockImplementation(async (path, options) => {
    if (path === "/api/assistant/") await awake;
    return usual(path, options);
  });
  responses[QUESTIONS] = {
    outcome: "answered",
    paragraphs: [[{ text: "It is 21 km.", sources: [] }]],
    sources: [],
    tools_used: [],
  };
  await askAboutBeeripmo("How long is it?");

  expect(await screen.findByText(/waking up/)).toBeInTheDocument();
  expect(global.fetch).not.toHaveBeenCalledWith(QUESTIONS, expect.anything());
  wake();
  expect(await screen.findByText("It is 21 km.")).toBeInTheDocument();
});

test("a visitor who reaches the limit is told when they can ask again", async () => {
  const usual = global.fetch.getMockImplementation();
  global.fetch.mockImplementation(async (path, options) =>
    path === QUESTIONS
      ? { ok: false, status: 429, json: async () => ({ reason: "visitor_limit" }) }
      : usual(path, options),
  );
  await askAboutBeeripmo("How long is it?");

  expect(await screen.findByText(/more tomorrow/)).toBeInTheDocument();
});

describe("the homepage search", () => {
  async function typeOnHomepage(text) {
    window.history.replaceState(null, "", "/");
    renderApp();
    await screen.findByText(/matched to 2 walks/);
    await userEvent.type(screen.getByLabelText("Find a walk"), text);
  }

  test("suggests walks, and a click opens one", async () => {
    await typeOnHomepage("grev");
    expect(screen.getAllByRole("option")).toHaveLength(1);

    await userEvent.click(screen.getByRole("option", { name: /Grevillea Walk/ }));

    expect(window.location.search).toBe("?walk=2122");
  });

  test("works with only the keyboard", async () => {
    await typeOnHomepage("walk{ArrowDown}{ArrowDown}");
    expect(screen.getByRole("option", { name: /Grevillea/ })).toHaveAttribute(
      "aria-selected",
      "true",
    );

    await userEvent.keyboard("{Enter}");

    expect(window.location.search).toBe("?walk=2122");
  });

  test("Escape closes the suggestions and keeps the text", async () => {
    await typeOnHomepage("beer{Escape}");

    expect(screen.queryByRole("option")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Find a walk")).toHaveValue("beer");
  });

  test("says so when nothing matches", async () => {
    await typeOnHomepage("wilsons");

    expect(screen.getByText(/National park walks are not included/)).toBeInTheDocument();
  });
});

test("a walk says how much of it is inside a recorded fire", async () => {
  responses["/data/sections.json"].features = [
    {
      type: "Feature",
      geometry: { type: "LineString", coordinates: [[143.2, -37.3], [143.3, -37.4]] },
      properties: { id: "2250", last_burnt: 2024 },
    },
  ];
  renderApp();
  await openWalk("Beeripmo");

  expect(await screen.findByText(/of the mapped track is inside/)).toBeInTheDocument();
  expect(screen.getAllByText("100%")).toHaveLength(2); // one to see, one to hear
});

describe("playing the fires in order", () => {
  const shown = () => screen.getByTestId("map").getAttribute("data-selected");

  async function startReplay() {
    renderApp();
    await openWalk("Beeripmo");
    const button = await screen.findByRole("button", { name: /Play the fires/ });
    jest.useFakeTimers();
    act(() => button.click());
  }

  afterEach(() => jest.useRealTimers());

  test("starts with the oldest and finishes with all of them", async () => {
    await startReplay();
    expect(shown()).toBe("f2");
    act(() => jest.advanceTimersByTime(1600));
    expect(shown()).toBe("f1");
    act(() => jest.advanceTimersByTime(1600));
    expect(shown()).toBeNull();
    expect(screen.getByRole("button", { name: /Play the fires/ })).toBeInTheDocument();
  });

  test("stops when someone chooses a fire", async () => {
    await startReplay();
    act(() => screen.getByRole("button", { name: /2024/ }).click());
    act(() => jest.advanceTimersByTime(5000));
    expect(shown()).toBe("f1");
  });

  test("stops when someone leaves the walk", async () => {
    await startReplay();
    act(() => screen.getByRole("button", { name: "All walks" }).click());
    act(() => jest.advanceTimersByTime(5000));
    expect(shown()).toBeNull();
  });
});
