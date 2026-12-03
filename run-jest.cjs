"use strict";

// Entry point for the test-execution launcher and the npm test scripts. It forwards every
// command-line argument to Jest unchanged; Jest sets the exit code for test failures, and a
// rejected run (for example an invalid configuration) sets a non-zero exit code here.
const { run } = require("jest");

run(process.argv.slice(2)).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
