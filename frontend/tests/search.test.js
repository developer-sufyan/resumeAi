import assert from "node:assert/strict";
import test from "node:test";
import { EMPTY_PREFERENCES } from "../src/lib/constants.js";
import { matchSchema, reportSchema } from "../src/lib/contracts.js";
import { matchesFilters, preferenceSchema, prepareSearch, sortMatches } from "../src/lib/search.js";

test("extracts the role, city, and salary from a natural-language query", () => {
  const input = "Find junior Python developer jobs in Karachi with a minimum salary of 80,000 PKR. I have experience with FastAPI.";
  const criteria = prepareSearch(input, EMPTY_PREFERENCES);
  assert.deepEqual(criteria.queries, [{ keywords: "junior Python developer", location: "Karachi" }]);
  assert.equal(criteria.filters.salaryMin, 80000);
});

test("explicit city and salary preferences override parsed values", () => {
  const criteria = prepareSearch("Find remote Python jobs in Karachi at least 80k", {
    ...EMPTY_PREFERENCES, location: "Lahore", salaryMin: 90000,
  });
  assert.equal(criteria.queries[0].location, "Lahore");
  assert.equal(criteria.filters.salaryMin, 90000);
  assert.equal(criteria.filters.mode, "Remote");
});

test("validates salary ranges and respects unavailable listing fields", () => {
  assert.equal(preferenceSchema.safeParse({ ...EMPTY_PREFERENCES, salaryMin: 100, salaryMax: 10 }).success, false);
  const match = { score: 94, job: { platform: "Indeed Pakistan", location: "Karachi" } };
  assert.equal(matchesFilters(match, { minScore: "90", location: "Karachi" }), true);
  assert.equal(matchesFilters(match, { salaryMin: "80000" }), false);
  assert.equal(matchesFilters(match, { employment: "Full-time" }), false);
});

test("sorts by reported salaries without assigning a value to unknown salaries", () => {
  const unknown = { score: 99, job: {} };
  const known = { score: 60, job: { salary_min: 90_000, salary_currency: "PKR" } };
  assert.deepEqual(sortMatches([unknown, known], "salary"), [known, unknown]);
});

test("validates report shape and rejects unsafe application URLs", () => {
  assert.equal(reportSchema.safeParse({ matches: [] }).success, false);
  const listing = { title: "Developer", platform: "Test", source: "fixture", url: "javascript:alert(1)" };
  assert.equal(matchSchema.safeParse({ job: listing, score: 90, recommendation: "Example" }).success, false);
});
