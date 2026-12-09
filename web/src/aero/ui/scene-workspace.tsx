"use client";

import { useState } from "react";
import type { LoadedScene } from "../data/load-scene";
import type { Mode } from "../data/scene-types";
import { interpolateForces, KMH_PER_METER_PER_SECOND, speedRangeKmh, startingSpeedKmh } from "../model/force-curve";
import { FlowLegend } from "./flow-legend";
import { ForceReadout } from "./force-readout";
import { ModeControl } from "./mode-control";
import { PressureLegend } from "./pressure-legend";
import { SceneStage } from "./scene-stage";
import { SpeedControl } from "./speed-control";
import { useMediaQuery } from "./use-media-query";

export function SceneWorkspace({ data }: { data: LoadedScene }) {
  const { scene } = data;
  const range = speedRangeKmh(scene.modes);
  const [mode, setMode] = useState<Mode>("CORNER_MODE");
  const [speedKmh, setSpeedKmh] = useState(() => startingSpeedKmh(scene.reference.reference_speed, range));
  const reducedMotion = useMediaQuery("(prefers-reduced-motion: reduce)");
  const current = scene.modes[mode];
  const forces = interpolateForces(current.force_curve, speedKmh / KMH_PER_METER_PER_SECOND);

  return (
    <div className="aero-body">
      <SceneStage
        data={data}
        mode={mode}
        speedKmh={speedKmh}
        forces={forces}
        moving={!reducedMotion && speedKmh > 0}
        reducedMotion={reducedMotion}
      />
      <div className="aero-panel">
        <ModeControl mode={mode} onChange={setMode} />
        <SpeedControl speedKmh={speedKmh} range={range} onChange={setSpeedKmh} />
        <ForceReadout forces={forces} />
        <FlowLegend illustration={current.streamlines.origin === "illustration"} animated={!reducedMotion} />
        <PressureLegend pressureMap={current.pressure_map} />
      </div>
    </div>
  );
}
