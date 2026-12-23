import { afterEach, describe, expect, it, vi } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import { loadSession } from "./load-session";

const URL_UNDER_TEST = new URL("https://example.com/track/session.json");
const trackLap = buildTestFixtureLap();
const session = buildTestFixtureSession(trackLap);

const answering =
  (body: string, status = 200) =>
  () =>
    Promise.resolve(new Response(body, { status }));

describe("loadSession", () => {
  afterEach(() => vi.restoreAllMocks());

  it("returns the session when the file agrees with the lap", async () => {
    const result = await loadSession(URL_UNDER_TEST, trackLap, answering(JSON.stringify(session)));

    expect(result).toEqual({ status: "ready", session });
  });

  it.each([
    ["missing", answering("", 404)],
    ["unreachable", answering("", 500)],
    ["unreachable", () => Promise.reject(new TypeError("offline"))],
    ["invalid", answering("not json")],
    ["invalid", answering("{}")],
    [
      "foreign",
      answering(
        JSON.stringify({ ...session, provenance: { ...session.provenance, data_manifest_sha256: "f".repeat(64) } }),
      ),
    ],
  ])("reports %s without throwing", async (status, fetcher) => {
    vi.spyOn(console, "error").mockImplementation(() => {});

    expect(await loadSession(URL_UNDER_TEST, trackLap, fetcher)).toEqual({ status });
  });

  it("logs why a file is invalid and stays quiet when it is only missing", async () => {
    const log = vi.spyOn(console, "error").mockImplementation(() => {});

    await loadSession(URL_UNDER_TEST, trackLap, answering("", 404));
    await loadSession(URL_UNDER_TEST, trackLap, answering("{}"));

    expect(log).toHaveBeenCalledTimes(1);
  });
});
