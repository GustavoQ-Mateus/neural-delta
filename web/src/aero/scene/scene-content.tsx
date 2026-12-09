"use client";

import { useEffect, useMemo, useRef, type RefObject } from "react";
import { Vector3 } from "three";
import type { LoadedScene } from "../data/load-scene";
import { MODES, type Mode } from "../data/scene-types";
import { bandsInRange, pressureBandEdges } from "../model/color-bands";
import { interpolateForces, KMH_PER_METER_PER_SECOND, largestForce } from "../model/force-curve";
import { blendTarget } from "../model/mode-transition";
import { BlendDriver } from "./blend-driver";
import { CarModel } from "./car-model";
import { FirstFrameMark } from "./first-frame-mark";
import { ForceArrows } from "./force-arrows";
import { LabelProjector, type LabelElements, type SceneAnchors } from "./label-projector";
import { OrbitCamera } from "./orbit-camera";
import { RedrawOnChange } from "./redraw-on-change";
import { measureScene } from "./scene-extents";
import type { ScenePalette } from "./scene-palette";
import { Streamlines } from "./streamlines";
import { WakePlane } from "./wake-plane";

const FLOOR_WIDTH = 4.4;

export type SceneContentProps = {
  data: LoadedScene;
  mode: Mode;
  speedKmh: number;
  moving: boolean;
  reducedMotion: boolean;
  palette: ScenePalette;
  labels: RefObject<LabelElements>;
  keyboardTarget: RefObject<HTMLElement | null>;
  resetRequest: number;
};

export function SceneContent(props: SceneContentProps) {
  const { data, mode, speedKmh, moving, reducedMotion, palette, labels, keyboardTarget, resetRequest } = props;
  const { scene, cars } = data;
  const blendRef = useRef(blendTarget(mode));
  const anchors = useRef<SceneAnchors>({ downforce: new Vector3(), drag: new Vector3(), wake: new Vector3() });
  const extents = useMemo(() => measureScene(data), [data]);
  const pressureScales = useMemo(
    () =>
      MODES.map((name) => {
        const { minimum, maximum } = scene.modes[name].pressure_map;
        const edges = pressureBandEdges(minimum, maximum);

        return { edges, bands: bandsInRange(edges, minimum, maximum) };
      }),
    [scene],
  );
  const largest = useMemo(() => largestForce(scene.modes), [scene]);
  const speed = speedKmh / KMH_PER_METER_PER_SECOND;
  const wake = scene.modes[mode].wake;

  useEffect(() => {
    anchors.current.wake.set((wake.x_range[0] + wake.x_range[1]) / 2, wake.y_range[1], wake.z);
  }, [wake]);

  return (
    <>
      <BlendDriver
        mode={mode}
        durationSeconds={reducedMotion ? 0 : scene.mode_transition_seconds}
        blendRef={blendRef}
      />
      <OrbitCamera bounds={extents.view} keyboardTarget={keyboardTarget} resetRequest={resetRequest} />
      <mesh position={extents.floor.position} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[FLOOR_WIDTH, extents.floor.length]} />
        <meshBasicMaterial color={palette.floor} />
      </mesh>
      {MODES.map((name, index) => {
        const side = index as 0 | 1;
        const current = scene.modes[name];

        return (
          <group key={name}>
            <CarModel
              car={cars[name]}
              side={side}
              blendRef={blendRef}
              colors={palette.pressure}
              edges={pressureScales[index].edges}
              bands={pressureScales[index].bands}
              ink={palette.ink}
            />
            <Streamlines
              lines={current.streamlines.lines}
              side={side}
              blendRef={blendRef}
              colors={palette.flow}
              speed={speed}
              moving={moving}
            />
            <WakePlane wake={current.wake} side={side} blendRef={blendRef} colors={palette.flow} ink={palette.ink} />
          </group>
        );
      })}
      <ForceArrows
        car={extents.car}
        corner={interpolateForces(scene.modes.CORNER_MODE.force_curve, speed)}
        straight={interpolateForces(scene.modes.STRAIGHT_MODE.force_curve, speed)}
        largest={largest}
        blendRef={blendRef}
        ink={palette.ink}
        anchors={anchors}
      />
      <LabelProjector anchors={anchors} elements={labels} />
      <RedrawOnChange />
      <FirstFrameMark />
    </>
  );
}
