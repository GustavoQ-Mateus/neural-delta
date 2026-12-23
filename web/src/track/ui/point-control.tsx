"use client";

import { useLocale, useTranslations } from "next-intl";
import type { Sample } from "../data/lap-types";
import { formatKilometers } from "../model/formats";
import { toKmh } from "../model/units";

type PointControlProps = {
  samples: Sample[];
  selected: number;
  onSelect: (index: number) => void;
};

export function PointControl({ samples, selected, onSelect }: PointControlProps) {
  const t = useTranslations("Track.readout");
  const locale = useLocale();
  const sample = samples[selected];

  return (
    <label className="track-control">
      <span className="track-heading">{t("control")}</span>
      <input
        type="range"
        className="track-range"
        min={0}
        max={samples.length - 1}
        value={selected}
        aria-valuetext={t("announcement", {
          distance: formatKilometers(sample.distance, locale),
          speed: Math.round(toKmh(sample.speed)),
          throttle: Math.round(sample.throttle * 100),
          brake: sample.brake ? "on" : "off",
          gear: sample.gear,
          interpolated: sample.interpolated ? "yes" : "no",
        })}
        onChange={(event) => onSelect(Number(event.target.value))}
      />
    </label>
  );
}
