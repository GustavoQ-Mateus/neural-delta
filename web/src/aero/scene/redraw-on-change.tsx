"use client";

import { useThree } from "@react-three/fiber";
import { useEffect } from "react";

export function RedrawOnChange() {
  const invalidate = useThree((state) => state.invalidate);

  useEffect(() => invalidate());

  return null;
}
