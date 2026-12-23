"use client";

import type { Track } from "../data/lap-types";
import type { SessionProblem } from "../data/load-session";
import type { LapModel } from "../model/lap-model";
import type { MapLayers } from "../model/map-scene";
import { LayerSwitches } from "./layer-switches";
import { LivePanel } from "./live-panel";
import { SessionNotice } from "./session-notice";
import { TimingTable } from "./timing-table";
import { TrackMap } from "./track-map";

type TrackPanelProps = {
  track: Track;
  model: LapModel;
  best: boolean[] | null;
  problem: SessionProblem;
  layers: MapLayers;
  onLayers: (layers: MapLayers) => void;
  rival: number;
  onRival: (rival: number) => void;
};

export function TrackPanel({ track, model, best, problem, layers, onLayers, rival, onRival }: TrackPanelProps) {
  const { race } = model;

  return (
    <>
      <TrackMap track={track} model={model} layers={layers} best={best} rival={rival} />
      <LivePanel model={model} best={best} rival={rival} />
      <div className="track-side">
        {race ? (
          <TimingTable session={race.session} rival={rival} onRival={onRival} />
        ) : (
          <SessionNotice problem={problem} />
        )}
        <LayerSwitches layers={layers} onChange={onLayers} />
      </div>
    </>
  );
}
