import type { Fetcher } from "./fetch-json";
import type { TrackLap } from "./lap-types";
import { LAP_PATH, loadLap } from "./load-lap";
import { loadSession, SESSION_PATH, type SessionResult } from "./load-session";

export type TrackData = { trackLap: TrackLap; session: SessionResult };

export async function loadTrackData(baseUrl: string, fetcher: Fetcher, signal?: AbortSignal): Promise<TrackData> {
  const trackLap = await loadLap(new URL(LAP_PATH, baseUrl), fetcher, signal);
  const session = await loadSession(new URL(SESSION_PATH, baseUrl), trackLap, fetcher, signal);

  return { trackLap, session };
}
