"use client";

import { useCallback, useEffect, useState } from "react";
import { DataLoadError, type LoadProblem } from "../data/fetch-json";
import type { TrackLap } from "../data/lap-types";
import { LAP_PATH, loadLap } from "../data/load-lap";
import { loadSession, SESSION_PATH, type SessionResult } from "../data/load-session";

export type TrackData = { trackLap: TrackLap; session: SessionResult };
export type TrackDataState =
  { status: "loading" } | { status: "failed"; problem: LoadProblem } | { status: "ready"; data: TrackData };

export function useTrackData(): { state: TrackDataState; retry: () => void } {
  const [state, setState] = useState<TrackDataState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    load(abort.signal).then(
      (data) => {
        if (!abort.signal.aborted) {
          setState({ status: "ready", data });
        }
      },
      (error: unknown) => {
        if (abort.signal.aborted) {
          return;
        }
        const problem = error instanceof DataLoadError ? error.problem : "unreachable";
        if (problem !== "missing") {
          console.error(error);
        }
        setState({ status: "failed", problem });
      },
    );

    return () => abort.abort();
  }, [attempt]);

  const retry = useCallback(() => {
    setState({ status: "loading" });
    setAttempt((previous) => previous + 1);
  }, []);

  return { state, retry };
}

async function load(signal: AbortSignal): Promise<TrackData> {
  const trackLap = await loadLap(new URL(LAP_PATH, document.baseURI), fetch, signal);
  const session = await loadSession(new URL(SESSION_PATH, document.baseURI), trackLap, fetch, signal);

  return { trackLap, session };
}
