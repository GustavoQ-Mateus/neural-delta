import { Mesh, type Group } from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MODES, PRESSURE_ATTRIBUTE, type AeroScene, type Mode } from "./scene-types";
import { validateScene } from "./validate-scene";

export const SCENE_PATH = "../../aero/scene.json";
export const LOADED_PRESSURE_ATTRIBUTE = PRESSURE_ATTRIBUTE.toLowerCase();

export type SceneProblem = "missing" | "unreachable" | "invalid" | "geometry";
export type LoadedScene = { scene: AeroScene; cars: Record<Mode, Group> };
type Fetcher = (url: URL, init: { signal?: AbortSignal }) => Promise<Response>;

export class SceneLoadError extends Error {
  readonly problem: SceneProblem;

  constructor(problem: SceneProblem, detail: string, options?: ErrorOptions) {
    super(`${problem}: ${detail}`, options);
    this.problem = problem;
  }
}

export async function loadScene(url: URL, fetcher: Fetcher = fetch, signal?: AbortSignal): Promise<LoadedScene> {
  const response = await request(url, fetcher, signal);
  if (!response.ok) {
    throw new SceneLoadError(response.status === 404 ? "missing" : "unreachable", `${response.status} on ${url}`);
  }

  const validation = validateScene(await readJson(response));
  if (!validation.valid) {
    throw new SceneLoadError("invalid", validation.problems.join("; "));
  }

  const { scene } = validation;
  const cars = await Promise.all(
    MODES.map(async (mode) => [mode, await loadCar(new URL(scene.modes[mode].geometry.path, url), fetcher, signal)]),
  );

  return { scene, cars: Object.fromEntries(cars) as Record<Mode, Group> };
}

export async function parseCar(content: ArrayBuffer): Promise<Group> {
  const { scene } = await new GLTFLoader().parseAsync(content, "");
  const meshes: Mesh[] = [];
  scene.traverse((object) => {
    if (object instanceof Mesh) {
      meshes.push(object);
    }
  });

  if (meshes.length === 0) {
    throw new Error("glTF without any mesh");
  }

  meshes.forEach(({ geometry }) => {
    if (!geometry.hasAttribute(LOADED_PRESSURE_ATTRIBUTE)) {
      throw new Error(`mesh without the ${PRESSURE_ATTRIBUTE} attribute`);
    }
    if (!geometry.hasAttribute("normal")) {
      geometry.computeVertexNormals();
    }
  });

  return scene;
}

async function request(url: URL, fetcher: Fetcher, signal?: AbortSignal): Promise<Response> {
  try {
    return await fetcher(url, { signal });
  } catch (error) {
    throw new SceneLoadError("unreachable", String(url), { cause: error });
  }
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch (error) {
    throw new SceneLoadError("invalid", "scene.json is not JSON", { cause: error });
  }
}

async function loadCar(url: URL, fetcher: Fetcher, signal?: AbortSignal): Promise<Group> {
  const response = await request(url, fetcher, signal);
  if (!response.ok) {
    throw new SceneLoadError("geometry", `${response.status} on ${url}`);
  }

  try {
    return await parseCar(await response.arrayBuffer());
  } catch (error) {
    throw new SceneLoadError("geometry", String(url), { cause: error });
  }
}
