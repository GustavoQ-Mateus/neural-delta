"use client";

import { Canvas } from "@react-three/fiber";
import { FIELD_OF_VIEW } from "./orbit-camera";
import { SceneContent, type SceneContentProps } from "./scene-content";

const PIXEL_RATIO_RANGE: [number, number] = [1, 1.5];

export function AeroCanvas(props: SceneContentProps) {
  return (
    <Canvas
      flat
      dpr={PIXEL_RATIO_RANGE}
      frameloop={props.moving ? "always" : "demand"}
      camera={{ fov: FIELD_OF_VIEW, near: 0.1, far: 200 }}
    >
      <SceneContent {...props} />
    </Canvas>
  );
}
