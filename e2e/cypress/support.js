// Do not use OpenStreetMap's free servers for tests. The walks still draw without it.
beforeEach(() => {
  cy.intercept("https://tile.openstreetmap.org/**", { statusCode: 204 });
});
