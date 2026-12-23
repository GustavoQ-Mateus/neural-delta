import type { StintCompound } from "../data/session-types";

const TYRE_LETTERS: Record<StintCompound, string> = {
  SOFT: "S",
  MEDIUM: "M",
  HARD: "H",
  INTERMEDIATE: "I",
  WET: "W",
};

export function TyreMark({ compound }: { compound: StintCompound }) {
  return (
    <span className="track-tyre" data-compound={compound} aria-hidden="true">
      {TYRE_LETTERS[compound]}
    </span>
  );
}
