import { jest } from "@jest/globals";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "./App.jsx";

// Jest has no graphics card, so the map is checked in a real browser instead.
jest.mock("./components/TrailMap.jsx", () => ({
  __esModule: true,
  default: ({ fires, selectedFireId }) => (
    <div data-testid="map" data-fires={fires.length} data-selected={selectedFireId} />
  ),
}));

function walk(id, name, extra = {}) {
  return {
    type: "Feature",
    geometry: { type: "MultiLineString", coordinates: [[[143.2, -37.3]]] },
    properties: {
      id,
      name,
      grade: "Grade 3",
      stated_distance_km: 21,
      distance_basis: "return",
      closure_status: "",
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
  },
  {
    id: "f2",
    name: null,
    type: "burn",
    season: 1994,
    start_date: null,
    overlap_m: 250,
    overlap_percent: 1.3,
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
  window.history.replaceState(null, "", "/");
  responses = {
    "/api/trails/": {
      type: "FeatureCollection",
      features: [
        walk("2250", "Beeripmo Walk"),
        walk("2122", "Grevillea Walk", { closure_status: "FULL CLOSURE" }),
      ],
    },
    "/api/trails/2250/fires/": { fires: FIRES },
    "/api/trails/2250/": DETAIL,
    "/api/trails/2122/fires/": { fires: [] },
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
      <App />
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
  window.history.replaceState(null, "", "/?walk=2250");
  renderApp();

  expect(
    await screen.findByRole("heading", { name: "Beeripmo Walk" }),
  ).toBeInTheDocument();
});

test("a failed load says so and offers a retry", async () => {
  delete responses["/api/trails/"];
  renderApp();

  expect(await screen.findByRole("alert")).toHaveTextContent("could not be loaded");
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
});
