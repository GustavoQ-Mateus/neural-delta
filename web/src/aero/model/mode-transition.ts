import type { Mode } from "../data/scene-types";

export function blendTarget(mode: Mode): number {
  return mode === "STRAIGHT_MODE" ? 1 : 0;
}

export function advanceBlend(current: number, target: number, deltaSeconds: number, durationSeconds: number): number {
  if (durationSeconds <= 0) {
    return target;
  }

  const step = deltaSeconds / durationSeconds;

  return current < target ? Math.min(target, current + step) : Math.max(target, current - step);
}

export function easeBlend(progress: number): number {
  return progress * progress * (3 - 2 * progress);
}
