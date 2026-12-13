import type { RefObject } from "react";

export type BlendRef = RefObject<number>;

export const HIDDEN_BELOW = 0.001;

export function modeWeight(blend: number, side: 0 | 1): number {
  return side === 1 ? blend : 1 - blend;
}
