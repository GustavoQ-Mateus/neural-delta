import { VELOCITY_BAND_EDGES } from "../model/color-bands";

const PRESSURE_BAND_COUNT = 7;

export const FLOW_TOKENS = Array.from({ length: VELOCITY_BAND_EDGES.length + 1 }, (_, band) => `--flow-${band + 1}`);
export const PRESSURE_TOKENS = Array.from({ length: PRESSURE_BAND_COUNT }, (_, band) => `--pressure-${band + 1}`);

export type ScenePalette = {
  scheme: "light" | "dark";
  flow: string[];
  pressure: string[];
  ink: string;
  floor: string;
};

export function readScenePalette(scheme: ScenePalette["scheme"]): ScenePalette {
  const styles = getComputedStyle(document.documentElement);
  const token = (name: string) => styles.getPropertyValue(name).trim();

  return {
    scheme,
    flow: FLOW_TOKENS.map(token),
    pressure: PRESSURE_TOKENS.map(token),
    ink: token("--color-ink"),
    floor: token("--scene-floor"),
  };
}
