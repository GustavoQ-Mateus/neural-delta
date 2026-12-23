"use client";

import { useCallback, useEffect, useState } from "react";
import type { TrackLap } from "../data/lap-types";
import { LAP_PATH, LapLoadError, loadLap, type LapProblem } from "../data/load-lap";

export type LapState =
  { status: "loading" } | { status: "failed"; problem: LapProblem } | { status: "ready"; trackLap: TrackLap };

export function useTrackLap(): { state: LapState; retry: () => void } {
  const [state, setState] = useState<LapState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    loadLap(new URL(LAP_PATH, document.baseURI), fetch, abort.signal).then(
      (trackLap) => {
        if (!abort.signal.aborted) {
          setState({ status: "ready", trackLap });
        }
      },
      (error: unknown) => {
        if (abort.signal.aborted) {
          return;
        }
        const problem = error instanceof LapLoadError ? error.problem : "unreachable";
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
