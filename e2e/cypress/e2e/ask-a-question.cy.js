// Real questions cost money and the answers vary, so these tests use a saved answer. The
// real agent is tested by the evaluation set.
const ANSWER = {
  outcome: "answered",
  paragraphs: [
    [
      { text: "A bushfire crossed the whole walk in 2024.", sources: [1] },
      { text: "Pack for cold nights.", sources: [] },
    ],
  ],
  sources: [
    {
      number: 1,
      title: "Fire History Scar",
      url: "https://discover.data.vic.gov.au/dataset/fire-history-scar",
      quotes: ["2024 bushfire: 18.6 km of the track"],
    },
  ],
  tools_used: ["get_fire_history"],
};

describe("Asking about a walk", () => {
  it("shows the source of each sentence, and marks one without a source", () => {
    cy.intercept("GET", "/api/assistant/", { available: true });
    cy.intercept("POST", "/api/trails/2250/questions/", ANSWER).as("question");
    cy.visit("/map?walk=2250");

    cy.contains("label", "Ask about this walk");
    cy.get("#question").type("Which fires crossed it?{enter}");

    cy.wait("@question")
      .its("request.body")
      .should("deep.equal", { question: "Which fires crossed it?" });
    cy.get(".answer").within(() => {
      cy.get("a.cite").should("have.attr", "href", "#source-1");
      cy.contains(".unsourced", "Pack for cold nights.");
      cy.contains("summary", "Fire History Scar").click();
      cy.contains("18.6 km of the track").should("be.visible");
      cy.contains("a", "current warnings");
      cy.contains("It can make mistakes.");
    });
  });

  it("keeps the rest of the page working when the assistant is off", () => {
    cy.visit("/map?walk=2250");

    cy.contains("button", "What should I pack?").click();

    cy.contains("The assistant is not switched on yet.");
    cy.contains("5 recorded fires cross this walk.");
  });
});
