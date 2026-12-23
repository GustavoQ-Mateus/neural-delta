"use client";

import { LapWorkspace } from "./lap-workspace";
import { LoadFailure } from "./load-failure";
import { LoadingLap } from "./loading-lap";
import { MissingLap } from "./missing-lap";
import { useTrackLap } from "./use-track-lap";
import "./track.css";

export function TrackViewer() {
  const { state, retry } = useTrackLap();

  if (state.status === "loading") {
    return <LoadingLap />;
  }
  if (state.status === "ready") {
    return <LapWorkspace trackLap={state.trackLap} />;
  }

  return state.problem === "missing" ? <MissingLap /> : <LoadFailure problem={state.problem} onRetry={retry} />;
}
