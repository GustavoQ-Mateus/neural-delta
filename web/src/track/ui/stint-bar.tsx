"use client";

import { useTranslations } from "next-intl";
import { stintSpans, type ClassificationRow } from "../model/classification";
import { PERCENT } from "../model/units";
import { TyreMark } from "./tyre-mark";

type StintBarProps = {
  row: ClassificationRow;
  axisMax: number;
};

const asPercent = (share: number) => `${share * PERCENT}%`;

export function StintBar({ row: { stints, bestLap }, axisMax }: StintBarProps) {
  const t = useTranslations("Track");
  const spans = stintSpans(stints, axisMax);
  const last = spans[spans.length - 1];
  const described = spans.map((span) =>
    t("classification.stint", {
      tyre: t(`tyre.${span.compound}`),
      first: span.first_lap,
      last: span.last_lap,
      age: span.tyre_age_at_end,
    }),
  );

  return (
    <div
      className="track-stints"
      role="img"
      aria-label={[...described, t("classification.bestLap", { lap: bestLap })].join("; ")}
    >
      {spans.map((span) => (
        <i
          key={span.first_lap}
          className="track-stint-line"
          data-compound={span.compound}
          style={{ left: asPercent(span.start), width: asPercent(span.length) }}
        />
      ))}
      {spans.map((span) => (
        <b key={span.first_lap} className="track-stint-start" style={{ left: asPercent(span.start) }}>
          <TyreMark compound={span.compound} />
        </b>
      ))}
      <b
        className="track-stint-end"
        data-compound={last.compound}
        style={{ left: asPercent(last.start + last.length) }}
      >
        {last.tyre_age_at_end}
      </b>
      <i className="track-best-lap" style={{ left: asPercent((bestLap - 0.5) / axisMax) }} />
    </div>
  );
}
