import { DataLoadError, fetchJson, type Fetcher, type LoadProblem } from "./fetch-json";
import type { TrackLap } from "./lap-types";
import type { SessionLaps } from "./session-types";
import { validateSession } from "./validate-session";

export const SESSION_PATH = "../../track/session.json";

export type SessionProblem = LoadProblem | "foreign";
export type SessionResult = { status: "ready"; session: SessionLaps } | { status: SessionProblem };

export async function loadSession(
  url: URL,
  trackLap: TrackLap,
  fetcher: Fetcher = fetch,
  signal?: AbortSignal,
): Promise<SessionResult> {
  try {
    const validation = validateSession(await fetchJson(url, fetcher, signal), trackLap);
    if (validation.status === "invalid") {
      throw new DataLoadError("invalid", validation.problems.join("; "));
    }

    return validation.status === "valid" ? { status: "ready", session: validation.session } : validation;
  } catch (error) {
    if (!(error instanceof DataLoadError)) {
      throw error;
    }
    if (error.problem !== "missing" && !signal?.aborted) {
      console.error(error);
    }

    return { status: error.problem };
  }
}
