import { describe, expect, it } from "vitest";
import { buildTestFixture } from "../fixtures/test-fixture-scene";
import { LOADED_PRESSURE_ATTRIBUTE, loadScene } from "./load-scene";

const SCENE_URL = new URL("https://example.test/aero/scene.json");
const { files } = buildTestFixture();

function serving(overrides: Record<string, Response | undefined> = {}) {
  return async (url: URL) => {
    const name = url.pathname.replace("/aero/", "");
    const content = files.get(name);

    return overrides[name] ?? (content ? new Response(content.slice()) : new Response(null, { status: 404 }));
  };
}

describe("loadScene", () => {
  it("scene and both cars load, with the pressure attribute the glTF loader exposes", async () => {
    const loaded = await loadScene(SCENE_URL, serving());

    const mesh = loaded.cars.STRAIGHT_MODE.getObjectByName("test-fixture-car");
    expect(LOADED_PRESSURE_ATTRIBUTE).toBe("_pressure_coefficient");
    expect(mesh).toHaveProperty(["geometry", "attributes", LOADED_PRESSURE_ATTRIBUTE, "itemSize"], 1);
  });

  it.each([
    ["missing", "scene.json", new Response(null, { status: 404 })],
    ["unreachable", "scene.json", new Response(null, { status: 503 })],
    ["invalid", "scene.json", new Response("<!DOCTYPE html>")],
    ["invalid", "scene.json", new Response("{}")],
    ["geometry", "test-fixture-corner.glb", new Response(null, { status: 404 })],
    ["geometry", "test-fixture-corner.glb", new Response("not a glb")],
  ])("failure is reported as %s when %s answers wrongly", async (problem, name, response) => {
    const loading = loadScene(SCENE_URL, serving({ [name]: response }));

    await expect(loading).rejects.toMatchObject({ problem });
  });

  it("car that parses but differs from the published hash is reported as geometry", async () => {
    const otherCar = files.get("test-fixture-straight.glb");

    const loading = loadScene(SCENE_URL, serving({ "test-fixture-corner.glb": new Response(otherCar?.slice()) }));

    await expect(loading).rejects.toMatchObject({ problem: "geometry", message: expect.stringContaining("sha256") });
  });

  it("network failure is reported as unreachable", async () => {
    const loading = loadScene(SCENE_URL, () => Promise.reject(new TypeError("Failed to fetch")));

    await expect(loading).rejects.toMatchObject({ problem: "unreachable" });
  });
});
