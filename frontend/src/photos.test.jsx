import { jest } from "@jest/globals";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { MemoryRouter, Route, Routes } from "react-router";

import PhotoGallery from "./components/PhotoGallery.jsx";
import MyPhotoPage from "./pages/MyPhotoPage.jsx";
import { useGallery } from "./photoApi.js";
import { readDetails } from "./photoFile.js";

// Jest cannot draw pictures, so reading and shrinking photos is checked in a browser.
jest.mock("./photoFile.js", () => ({
  __esModule: true,
  isoDay: () => "2026-12-18",
  readDetails: jest.fn(),
  shrink: async () => new Blob(["small"], { type: "image/jpeg" }),
}));

const WATTLE = {
  id: 7,
  name: "Acacia dealbata",
  common_name: "Silver Wattle",
  score: 0.82,
  verdict: "unconfirmed",
  votes: 0,
  official: {
    name: "Acacia dealbata",
    status: "native",
    ffg: "",
    epbc: "",
    has_threatened_form: false,
    url: "https://example.org/wattle",
  },
};
const ORCHID = {
  ...WATTLE,
  id: 8,
  name: "Caladenia rosella",
  common_name: "",
  official: { ...WATTLE.official, status: "threatened", ffg: "Critically Endangered" },
};

function photo(id, extra) {
  return {
    id,
    trail_id: "2250",
    image: `/photos/${id}.jpg`,
    caption: "",
    contributor: "",
    taken_on: null,
    location: null,
    section: null,
    location_hidden: false,
    plants: [],
    ...extra,
  };
}

let gallery;
let server;

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function showModal() {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function close() {
    this.open = false;
    this.dispatchEvent(new Event("close"));
  };
  URL.createObjectURL = () => "blob:preview";
  URL.revokeObjectURL = () => {};
  readDetails.mockResolvedValue({ location: null, takenOn: "" });

  gallery = { status: 200, body: { photos: [] } };
  server = jest.fn(async () => ({ status: 200, body: {} }));
  global.fetch = jest.fn(async (path, options) => {
    let reply;
    if (path === "/photos/gallery.json") reply = gallery;
    else if (path === "/api/assistant/") reply = { status: 200, body: { available: true } };
    else reply = await server(path, options);
    return {
      ok: reply.status < 400,
      status: reply.status,
      json: async () => reply.body,
    };
  });
});

function Gallery() {
  const photos = useGallery();
  const [openId, setOpenId] = useState(null);
  return (
    <PhotoGallery
      trail={{ id: "2250", name: "Beeripmo Walk" }}
      photos={photos}
      openId={openId}
      onOpen={setOpenId}
    />
  );
}

function show(page, address = "/") {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[address]}>
        <Routes>
          <Route path="/" element={page} />
          <Route path="/photo/:id" element={page} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

test("a gallery that does not exist yet is empty, not an error", async () => {
  gallery = { status: 404, body: {} };
  show(<Gallery />);

  expect(await screen.findByText("No photos of this walk yet.")).toBeInTheDocument();
});

test("photos can be filtered by section and kind of plant", async () => {
  gallery.body.photos = [
    photo("a", { caption: "Wattle", section: 2, plants: [WATTLE] }),
    photo("b", { caption: "View", section: 5 }),
    photo("c", { caption: "Orchid", plants: [ORCHID], location_hidden: true }),
  ];
  show(<Gallery />);

  await userEvent.selectOptions(await screen.findByLabelText("Section"), "5");
  expect(screen.getByText("View")).toBeInTheDocument();
  expect(screen.queryByText("Wattle")).not.toBeInTheDocument();

  await userEvent.selectOptions(screen.getByLabelText("Section"), "");
  await userEvent.selectOptions(screen.getByLabelText("Show"), "threatened");
  expect(screen.getByText("Orchid")).toBeInTheDocument();
  expect(screen.queryByText("View")).not.toBeInTheDocument();
});

test("a rare plant says why its place is missing and what the law says", async () => {
  gallery.body.photos = [
    photo("c", { caption: "Orchid", plants: [ORCHID], location_hidden: true }),
  ];
  show(<Gallery />);
  await userEvent.click(await screen.findByText("Orchid"));

  const dialog = within(screen.getByRole("dialog"));
  expect(dialog.getByText("Threatened")).toBeInTheDocument();
  expect(dialog.getByText(/Victorian law lists it as critically endangered/)).toBeVisible();
  expect(dialog.getByText(/its exact place is not shown/)).toBeInTheDocument();
  expect(dialog.getByText("Likely", { exact: false })).toHaveTextContent("82% match");
});

test("an invasive plant shows its official rating", async () => {
  const gorse = {
    ...WATTLE,
    common_name: "Gorse",
    official: {
      ...WATTLE.official,
      status: "invasive",
      weed_rating: "High Risk",
      is_declared_weed: true,
    },
  };
  gallery.body.photos = [photo("g", { caption: "By the track", plants: [gorse] })];
  show(<Gallery />);
  await userEvent.selectOptions(await screen.findByLabelText("Show"), "invasive");
  await userEvent.click(screen.getByText("By the track"));

  const dialog = within(screen.getByRole("dialog"));
  expect(dialog.getByText("Invasive")).toBeInTheDocument();
  expect(dialog.getByText(/Official weed rating: high risk/)).toHaveTextContent(
    "declared noxious weed",
  );
});

test("a vote is sent and the new result is shown", async () => {
  gallery.body.photos = [photo("a", { caption: "Wattle", plants: [WATTLE] })];
  server.mockResolvedValue({ status: 200, body: { verdict: "confirmed", votes: 3 } });
  show(<Gallery />);
  await userEvent.click(await screen.findByText("Wattle"));
  await userEvent.click(screen.getByRole("button", { name: "Yes" }));

  expect(await screen.findByText("Confirmed by visitors")).toBeInTheDocument();
  expect(screen.getByText("3 votes")).toBeInTheDocument();
  expect(server).toHaveBeenCalledWith(
    "/api/sightings/7/votes/",
    expect.objectContaining({ body: '{"agrees":true}' }),
  );
});

async function choosePhoto() {
  await userEvent.click(await screen.findByText("Share a photo of this walk"));
  await userEvent.upload(
    screen.getByLabelText("Choose a photo"),
    new File(["x"], "plant.jpg", { type: "image/jpeg" }),
  );
}

test("sharing sends the details and shows the plant and a private link", async () => {
  readDetails.mockResolvedValue({
    location: { latitude: -37.31, longitude: 143.25 },
    takenOn: "2026-12-01",
  });
  server.mockResolvedValue({
    status: 201,
    body: {
      id: "abc",
      delete_key: "secret",
      identified: true,
      location_hidden: true,
      plants: [ORCHID],
    },
  });
  show(<Gallery />);
  await choosePhoto();
  await screen.findByText(/Share where it was taken/);
  await userEvent.type(screen.getByLabelText("Caption (optional)"), "By the creek");
  await userEvent.click(screen.getByRole("checkbox", { name: /I took this photo/ }));
  await userEvent.click(screen.getByRole("button", { name: "Share photo" }));

  expect(await screen.findByText(/waiting for review/)).toBeInTheDocument();
  expect(screen.getByText(/may be a rare plant/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Check or delete your photo" })).toHaveAttribute(
    "href",
    "/photo/abc#secret",
  );
  const sent = Object.fromEntries(server.mock.calls[0][1].body);
  expect(sent).toMatchObject({
    caption: "By the creek",
    taken_on: "2026-12-01",
    latitude: "-37.31",
    longitude: "143.25",
    agreed: "true",
  });
});

test("the place is not sent when the person unticks it", async () => {
  readDetails.mockResolvedValue({
    location: { latitude: -37.31, longitude: 143.25 },
    takenOn: "",
  });
  server.mockResolvedValue({ status: 400, body: { message: "Please try tomorrow." } });
  show(<Gallery />);
  await choosePhoto();
  await userEvent.click(
    await screen.findByRole("checkbox", { name: /Share where it was taken/ }),
  );
  await userEvent.click(screen.getByRole("checkbox", { name: /I took this photo/ }));
  await userEvent.click(screen.getByRole("button", { name: "Share photo" }));

  expect(await screen.findByText("Please try tomorrow.")).toBeInTheDocument();
  expect(server.mock.calls[0][1].body.has("latitude")).toBe(false);
  // The form is still there, so nothing has to be typed again.
  expect(screen.getByLabelText("Caption (optional)")).toBeInTheDocument();
});

test("the private page asks before deleting and sends the key", async () => {
  server.mockImplementation(async (path, options) =>
    options.method === "DELETE"
      ? { status: 204 }
      : { status: 200, body: { trail: "Beeripmo Walk", status: "waiting", plants: [] } },
  );
  show(<MyPhotoPage />, "/photo/abc#secret");

  await userEvent.click(await screen.findByRole("button", { name: "Delete this photo" }));
  expect(server).toHaveBeenCalledTimes(1);
  await userEvent.click(screen.getByRole("button", { name: "Yes, delete it" }));

  expect(await screen.findByText("Your photo has been deleted.")).toBeInTheDocument();
  expect(server).toHaveBeenLastCalledWith("/api/photos/abc/", {
    method: "DELETE",
    headers: { "X-Delete-Key": "secret" },
  });
});
