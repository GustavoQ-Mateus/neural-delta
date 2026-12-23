import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import type { TrackLap } from "./lap-types";
import { validateLap } from "./validate-lap";

function changed(change: (document: TrackLap) => void): TrackLap {
  const document = buildTestFixtureLap();
  change(document);

  return document;
}

function withField(path: (document: TrackLap) => object, field: string): TrackLap {
  return changed((document) => Object.assign(path(document), { [field]: "anything" }));
}

describe("lap validation", () => {
  it("synthetic lap is accepted", () => {
    expect(validateLap(buildTestFixtureLap())).toMatchObject({ valid: true });
  });

  it.each([
    ["at the root", withField((document) => document, "driver_name")],
    ["in the lap", withField((document) => document.lap, "driver_number")],
    ["in a sample", withField((document) => document.lap.samples[0], "driver_acronym")],
    ["in the track", withField((document) => document.track, "team_name")],
  ])("driver identity %s is rejected", (_, document) => {
    expect(validateLap(document)).toMatchObject({ valid: false });
  });

  it.each([
    [
      "centerline_distance with a value missing",
      changed((document) => document.track.centerline_distance.pop()),
      "one value per centerline point",
    ],
    [
      "centerline_distance that does not start at 0",
      changed((document) => (document.track.centerline_distance[0] = 1)),
      "start at 0",
    ],
    [
      "centerline_distance that goes back",
      changed((document) => (document.track.centerline_distance[2] = document.track.centerline_distance[1])),
      "centerline_distance must increase",
    ],
    [
      "centerline_distance that reaches the length",
      changed((document) => document.track.centerline_distance.splice(-1, 1, document.track.length)),
      "centerline_distance must increase",
    ],
    ["samples out of order", changed((document) => document.lap.samples.reverse()), "sample distances"],
    [
      "a sample past the track length",
      changed((document) => (document.lap.samples.at(-1)!.distance = document.track.length + 1)),
      "sample distances",
    ],
  ])("%s is rejected", (_, document, problem) => {
    const validation = validateLap(document);

    expect(validation).toMatchObject({ valid: false });
    expect(validation.valid ? "" : validation.problems.join("; ")).toContain(problem);
  });

  it("problem of the schema names where it is", () => {
    const validation = validateLap(changed((document) => (document.lap.samples[0].throttle = 2)));

    expect(validation.valid ? "" : validation.problems[0]).toContain("/lap/samples/0/throttle");
  });
});
