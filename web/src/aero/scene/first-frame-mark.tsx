"use client";

import { useFrame } from "@react-three/fiber";
import { useRef } from "react";

const FIRST_FRAME_MARK = "aero-first-frame";

export function FirstFrameMark() {
  const marked = useRef(false);

  useFrame(() => {
    if (!marked.current) {
      marked.current = true;
      requestAnimationFrame(() => performance.mark(FIRST_FRAME_MARK));
    }
  });

  return null;
}
