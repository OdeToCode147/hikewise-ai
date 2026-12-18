describe("Finding a walk", () => {
  it("goes from the homepage to a walk's fire history", () => {
    cy.visit("/");
    cy.get("#search").type("Beeripmo{enter}");

    cy.contains("Showing 1 of 194 walks.");
    cy.contains("button", "Beeripmo Walk").click();

    cy.location("search").should("include", "walk=2250");
    cy.contains("h1", "Beeripmo Walk");
    cy.contains("5 recorded fires cross this walk.");
    cy.get(".fire").first().should("contain", "2024").and("contain", "Bushfire");
    cy.contains("That does not mean it is open.");
  });

  it("suggests walks while you type", () => {
    cy.visit("/");
    cy.contains("matched to 194 walks");
    cy.get("#search").type("beer");
    cy.contains("[role=option]", "Beeripmo Walk").should("be.visible").click();

    cy.location("search").should("equal", "?walk=2250");
    cy.contains(".burnt-track strong", "100%");
  });

  it("plays the fires in order, oldest first", () => {
    cy.visit("/map?walk=2250");
    cy.get("canvas", { timeout: 20000 }).should("be.visible");
    cy.contains("button", "Play the fires in order").click();

    cy.contains(".replay-year", "1985").should("be.visible");
    // Five fires at 1.6 seconds each.
    cy.contains(".replay-year", "2024", { timeout: 12000 }).should("be.visible");
    cy.contains("button", "Play the fires in order");
    cy.get(".replay-year").should("not.exist");
  });

  it("draws the map", () => {
    cy.visit("/map?walk=2250");

    cy.get("canvas", { timeout: 20000 }).should("be.visible");
    cy.contains("The map could not be drawn").should("not.exist");
  });

  it("says so when a browser cannot draw the map", () => {
    cy.visit("/map?walk=2250", {
      onBeforeLoad(page) {
        page.HTMLCanvasElement.prototype.getContext = () => null;
      },
    });

    cy.contains("The map could not be drawn in this browser.");
    cy.contains("5 recorded fires cross this walk.");
  });

  it("filters walks, says when none match, and starts again", () => {
    cy.visit("/map");
    cy.get("input[type=search]").type("wilsons promontory");
    cy.contains("National park walks are not included yet.");

    cy.contains("button", "Clear filters").click();

    cy.contains("Showing 194 of 194 walks.");
    cy.get("input[type=search]").should("have.value", "");
  });

  it("offers a GPX file that really is a track", () => {
    cy.visit("/map?walk=2250");
    cy.contains("a", "GPX file")
      .invoke("attr", "href")
      .then((address) => cy.request(address))
      .its("body")
      .should("include", "<trkpt");
  });

  it("fits on a phone", () => {
    cy.viewport(390, 844);
    for (const page of ["/", "/map?walk=2250", "/about"]) {
      cy.visit(page);
      cy.get("h1").should("be.visible");
      cy.document().then(({ documentElement }) => {
        expect(documentElement.scrollWidth, page).to.be.at.most(390);
      });
    }
  });
});
