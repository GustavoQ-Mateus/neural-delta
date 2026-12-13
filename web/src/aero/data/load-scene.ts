import { Mesh, type Group } from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MODES, PRESSURE_ATTRIBUTE, type AeroScene, type Mode, type SceneMode } from "./scene-types";
import { validateScene } from "./validate-scene";

export const SCENE_PATH = "../../aero/scene.json";
export const LOADED_PRESSURE_ATTRIBUTE = PRESSURE_ATTRIBUTE.toLowerCase();

export type SceneProblem = "missing" | "unreachable" | "invalid" | "geometry";
export type LoadedScene = { scene: AeroScene; cars: Record<Mode, Group> };
const HASH_ALGORITHM = "SHA-256";
const HEX_RADIX = 16;
const HEX_DIGITS_PER_BYTE = 2;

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
    MODES.map(async (mode) => [mode, await loadCar(url, scene.modes[mode].geometry, fetcher, signal)]),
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

async function loadCar(
  sceneUrl: URL,
  geometry: SceneMode["geometry"],
  fetcher: Fetcher,
  signal?: AbortSignal,
): Promise<Group> {
  const url = new URL(geometry.path, sceneUrl);
  const response = await request(url, fetcher, signal);
  if (!response.ok) {
    throw new SceneLoadError("geometry", `${response.status} on ${url}`);
  }

  const content = await readGeometry(response, url);
  if ((await sha256Of(content)) !== geometry.sha256) {
    throw new SceneLoadError("geometry", `sha256 mismatch on ${url}`);
  }

  try {
    return await parseCar(content);
  } catch (error) {
    throw new SceneLoadError("geometry", String(url), { cause: error });
  }
}

async function readGeometry(response: Response, url: URL): Promise<ArrayBuffer> {
  try {
    return await response.arrayBuffer();
  } catch (error) {
    throw new SceneLoadError("geometry", String(url), { cause: error });
  }
}

async function sha256Of(content: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest(HASH_ALGORITHM, content);

  return Array.from(new Uint8Array(digest), (byte) => byte.toString(HEX_RADIX).padStart(HEX_DIGITS_PER_BYTE, "0")).join(
    "",
  );
}
