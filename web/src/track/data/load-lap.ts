import type { TrackLap } from "./lap-types";
import { validateLap } from "./validate-lap";

export const LAP_PATH = "../../track/lap.json";

export type LapProblem = "missing" | "unreachable" | "invalid";

type Fetcher = (url: URL, init: { signal?: AbortSignal }) => Promise<Response>;

export class LapLoadError extends Error {
  readonly problem: LapProblem;

  constructor(problem: LapProblem, detail: string, options?: ErrorOptions) {
    super(`${problem}: ${detail}`, options);
    this.problem = problem;
  }
}

export async function loadLap(url: URL, fetcher: Fetcher = fetch, signal?: AbortSignal): Promise<TrackLap> {
  const validation = validateLap(parse(await download(url, fetcher, signal)));
  if (!validation.valid) {
    throw new LapLoadError("invalid", validation.problems.join("; "));
  }

  return validation.trackLap;
}

async function download(url: URL, fetcher: Fetcher, signal?: AbortSignal): Promise<string> {
  let response: Response;
  try {
    response = await fetcher(url, { signal });
  } catch (error) {
    throw new LapLoadError("unreachable", String(url), { cause: error });
  }

  if (!response.ok) {
    throw new LapLoadError(response.status === 404 ? "missing" : "unreachable", `${response.status} on ${url}`);
  }

  try {
    return await response.text();
  } catch (error) {
    throw new LapLoadError("unreachable", String(url), { cause: error });
  }
}

function parse(content: string): unknown {
  try {
    return JSON.parse(content);
  } catch (error) {
    throw new LapLoadError("invalid", "lap.json is not JSON", { cause: error });
  }
}
