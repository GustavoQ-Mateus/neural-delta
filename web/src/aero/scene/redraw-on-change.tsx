"use client";

import { useThree } from "@react-three/fiber";
import { useEffect } from "react";

const CONTEXT_RESTORED = "webglcontextrestored";

export function RedrawOnChange() {
  const invalidate = useThree((state) => state.invalidate);
  const canvas = useThree((state) => state.gl.domElement);

  useEffect(() => invalidate());

  useEffect(() => {
    const redraw = () => invalidate();
    canvas.addEventListener(CONTEXT_RESTORED, redraw);

    return () => canvas.removeEventListener(CONTEXT_RESTORED, redraw);
  }, [canvas, invalidate]);

  return null;
}
