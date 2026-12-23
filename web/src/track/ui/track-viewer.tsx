"use client";

import { LapWorkspace } from "./lap-workspace";
import { LoadFailure } from "./load-failure";
import { LoadingLap } from "./loading-lap";
import { MissingLap } from "./missing-lap";
import { useTrackData } from "./use-track-data";
import "./track.css";

export function TrackViewer() {
  const { state, retry } = useTrackData();

  if (state.status === "loading") {
    return <LoadingLap />;
  }
  if (state.status === "ready") {
    return <LapWorkspace trackLap={state.data.trackLap} />;
  }

  return state.problem === "missing" ? <MissingLap /> : <LoadFailure problem={state.problem} onRetry={retry} />;
}
