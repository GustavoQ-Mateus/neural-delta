import { DataLoadError, fetchJson, type Fetcher } from "./fetch-json";
import type { TrackLap } from "./lap-types";
import { validateLap } from "./validate-lap";

export const LAP_PATH = "../../track/lap.json";

export async function loadLap(url: URL, fetcher: Fetcher = fetch, signal?: AbortSignal): Promise<TrackLap> {
  const validation = validateLap(await fetchJson(url, fetcher, signal));
  if (!validation.valid) {
    throw new DataLoadError("invalid", validation.problems.join("; "));
  }

  return validation.trackLap;
}
