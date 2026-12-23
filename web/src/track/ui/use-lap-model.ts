"use client";

import { useEffect, useState } from "react";
import type { TrackData } from "../data/load-track-data";
import { buildLapModel, type LapModel } from "../model/lap-model";
import type { Scheduler } from "../model/playback";

const BROWSER_SCHEDULER: Scheduler = {
  now: () => performance.now(),
  request: (callback) => requestAnimationFrame(() => callback()),
  cancel: (handle) => cancelAnimationFrame(handle),
};

export function useLapModel(data: TrackData): LapModel {
  const [model] = useState(() => buildLapModel(data, BROWSER_SCHEDULER));

  useEffect(() => () => model.race?.playback.pause(), [model]);

  return model;
}
