"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useId } from "react";
import type { SpeedRange } from "../model/force-curve";

type SpeedControlProps = {
  speedKmh: number;
  range: SpeedRange;
  onChange: (speedKmh: number) => void;
};

export function SpeedControl({ speedKmh, range, onChange }: SpeedControlProps) {
  const t = useTranslations("Aero.speed");
  const format = useFormatter();
  const id = useId();
  const text = (value: number) => t("value", { value: format.number(value) });

  return (
    <div className="aero-block">
      <div className="aero-speed-head">
        <label className="aero-heading" htmlFor={id}>
          {t("label")}
        </label>
        <output className="aero-speed-value" htmlFor={id} aria-live="off">
          {text(speedKmh)}
        </output>
      </div>
      <input
        id={id}
        className="aero-range"
        type="range"
        min={range.minimum}
        max={range.maximum}
        step={1}
        value={speedKmh}
        aria-valuetext={text(speedKmh)}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      <div className="aero-range-ends" aria-hidden="true">
        <span>{text(range.minimum)}</span>
        <span>{text(range.maximum)}</span>
      </div>
    </div>
  );
}
