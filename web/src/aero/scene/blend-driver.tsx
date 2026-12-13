"use client";

import { useFrame } from "@react-three/fiber";
import { useRef } from "react";
import type { Mode } from "../data/scene-types";
import { advanceBlend, blendTarget, easeBlend } from "../model/mode-transition";
import type { BlendRef } from "./blend";

const LONGEST_FRAME_SECONDS = 1 / 30;

type BlendDriverProps = {
  mode: Mode;
  durationSeconds: number;
  blendRef: BlendRef;
};

export function BlendDriver({ mode, durationSeconds, blendRef }: BlendDriverProps) {
  const progress = useRef(blendTarget(mode));

  useFrame(({ invalidate }, delta) => {
    const target = blendTarget(mode);
    if (progress.current !== target) {
      const frame = Math.min(delta, LONGEST_FRAME_SECONDS);
      progress.current = advanceBlend(progress.current, target, frame, durationSeconds);
      invalidate();
    }
    blendRef.current = easeBlend(progress.current);
  });

  return null;
}
