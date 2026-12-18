const { defineConfig } = require("cypress");

module.exports = defineConfig({
  screenshotOnRunFailure: true,
  video: false,
  e2e: {
    baseUrl: "http://localhost:5180",
    supportFile: "cypress/support.js",
    setupNodeEvents(on) {
      // Test computers have no graphics card, so let Chrome draw the map in software.
      on("before:browser:launch", (browser, options) => {
        options.args.push("--use-angle=swiftshader", "--enable-unsafe-swiftshader");
        return options;
      });
    },
  },
});
