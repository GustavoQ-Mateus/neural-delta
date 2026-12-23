"use client";

import type { SessionProblem } from "../data/load-session";
import { STINT_COMPOUNDS } from "../data/session-types";
import type { LapModel } from "../model/lap-model";
import { ClassificationTable } from "./classification-table";
import { SessionNotice } from "./session-notice";
import { TyreLegend } from "./tyre-legend";

type TimesPanelProps = {
  model: LapModel;
  problem: SessionProblem;
  rival: number;
  onRival: (rival: number) => void;
};

export function TimesPanel({ model: { race }, problem, rival, onRival }: TimesPanelProps) {
  if (!race) {
    return <SessionNotice problem={problem} />;
  }

  const used = new Set(race.session.drivers.flatMap(({ stints }) => stints.map(({ compound }) => compound)));

  return (
    <>
      <ClassificationTable session={race.session} rival={rival} onRival={onRival} />
      <TyreLegend compounds={STINT_COMPOUNDS.filter((compound) => used.has(compound))} />
    </>
  );
}
