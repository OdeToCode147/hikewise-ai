const REVIEW_PAGE = "http://web:8000";
const CAPTION = "Green hill near the start";

/** Does what the reviewer does, on the real review page. */
function approveWaitingPhoto() {
  cy.origin(REVIEW_PAGE, () => {
    cy.visit("/admin/community/photo/");
    cy.get("#id_username").type("reviewer");
    cy.get("#id_password").type("only-for-browser-tests{enter}");
    cy.get("input.action-select").should("have.length", 1).check();
    cy.get("select[name=action]").select("Approve and publish");
    cy.contains("button", /go|run/i).click();
    cy.contains("1 photos are now approved.");
  });
}

describe("Sharing a photo", () => {
  it("is private until approved, then public, then gone when its owner deletes it", () => {
    cy.visit("/map?walk=2250");
    cy.contains("No photos of this walk yet.");

    cy.contains("summary", "Share a photo").click();
    cy.get("input[type=file]").selectFile("cypress/fixtures/on-the-walk.jpg");
    cy.contains("Share where it was taken.");
    cy.get("textarea[name=caption]").type(CAPTION);
    cy.contains("label", "I took this photo").find("input").check();
    cy.contains("button", "Share photo").click();

    cy.contains("Your photo is waiting for review.", { timeout: 20000 });
    cy.contains("a", "Check or delete your photo")
      .invoke("attr", "href")
      .then((ownPage) => {
        const photoId = ownPage.match(/photo\/([^#]+)/)[1];

        cy.log("Nobody else can see it yet");
        cy.request({ url: `${REVIEW_PAGE}/photos/${photoId}.jpg`, failOnStatusCode: false })
          .its("status")
          .should("equal", 404);
        cy.visit("/map?walk=2250");
        cy.contains("No photos of this walk yet.");

        approveWaitingPhoto();

        cy.log("Now everyone can");
        cy.visit("/map?walk=2250");
        cy.contains("button", CAPTION).click();
        cy.get("dialog")
          .should("contain", "section")
          .find("img")
          .should(([image]) => expect(image.naturalWidth).to.be.greaterThan(0));

        cy.log("A wrong link does not open it");
        cy.visit(`/photo/${photoId}#wrong-key`);
        cy.contains("This photo was not found.");

        cy.log("Its owner deletes it");
        cy.visit("/");
        cy.visit(ownPage);
        cy.contains("everyone can see it");
        cy.contains("button", "Delete this photo").click();
        cy.contains("button", "Yes, delete it").click();
        cy.contains("Your photo has been deleted.");
        cy.visit("/map?walk=2250");
        cy.contains("No photos of this walk yet.");
      });
  });

  it("refuses a photo taken far from the walk", () => {
    cy.visit("/map?walk=10012");
    cy.contains("summary", "Share a photo").click();
    cy.get("input[type=file]").selectFile("cypress/fixtures/on-the-walk.jpg");
    cy.contains("label", "I took this photo").find("input").check();
    cy.contains("button", "Share photo").click();

    cy.contains("km from", { timeout: 20000 });
  });
});
