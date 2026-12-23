import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { LAP_PATH, loadLap } from "./load-lap";

const PAGE = "http://localhost/pt-BR/track/";
const url = new URL(LAP_PATH, PAGE);

function answering(body: string, status = 200) {
  return () => Promise.resolve(new Response(body, { status }));
}

describe("lap loading", () => {
  it("file sits at the site root, outside the locale of the page", () => {
    expect(url.pathname).toBe("/track/lap.json");
  });

  it("valid file is returned", async () => {
    const document = buildTestFixtureLap();

    await expect(loadLap(url, answering(JSON.stringify(document)))).resolves.toEqual(document);
  });

  it.each([
    ["absent file", answering("", 404), "missing"],
    ["server failure", answering("", 500), "unreachable"],
    ["network failure", () => Promise.reject(new TypeError("fetch failed")), "unreachable"],
    ["page instead of JSON", answering("<!doctype html>"), "invalid"],
    ["JSON outside the contract", answering('{"schema_version":"1.0.0"}'), "invalid"],
  ])("%s is reported as %s", async (_, fetcher, problem) => {
    await expect(loadLap(url, fetcher)).rejects.toMatchObject({ problem });
  });
});
