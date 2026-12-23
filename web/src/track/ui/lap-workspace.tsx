"use client";

import { useState } from "react";
import type { TrackLap } from "../data/lap-types";
import { nearestSampleIndex } from "../model/samples";
import { LapFacts } from "./lap-facts";
import { MapCredits } from "./map-credits";
import { PointControl } from "./point-control";
import { PointReadout } from "./point-readout";
import { TrackMap } from "./track-map";

export function LapWorkspace({ trackLap }: { trackLap: TrackLap }) {
  const [selected, setSelected] = useState(0);
  const { track, lap, credits } = trackLap;
  const sample = lap.samples[selected];
  const selectDistance = (distance: number) => setSelected(nearestSampleIndex(lap.samples, distance, track.length));

  return (
    <div className="track-body">
      <div className="track-stage">
        <TrackMap track={track} distance={sample.distance} onSelect={selectDistance} />
        <MapCredits credits={credits} />
      </div>
      <div className="track-panel">
        <LapFacts trackId={track.id} lap={lap} />
        <PointControl samples={lap.samples} selected={selected} onSelect={setSelected} />
        <PointReadout sample={sample} />
      </div>
    </div>
  );
}
