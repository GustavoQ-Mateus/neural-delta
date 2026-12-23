"use client";

import { useTranslations } from "next-intl";
import { toKmh } from "../model/units";

const GAUGE_MAXIMUM_KMH = 350;
const RADIUS = 92;
const SWEEP_DEGREES = 240;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const SWEEP_LENGTH = (CIRCUMFERENCE * SWEEP_DEGREES) / 360;

export function SpeedGauge({ speed, gear }: { speed: number; gear: number }) {
  const t = useTranslations("Track.live");
  const kmh = Math.round(toKmh(speed));
  const share = Math.min(1, kmh / GAUGE_MAXIMUM_KMH);
  const arc = (length: number) => ({
    cx: 110,
    cy: 110,
    r: RADIUS,
    strokeDasharray: `${length} ${CIRCUMFERENCE}`,
    transform: "rotate(150 110 110)",
  });

  return (
    <svg
      className="track-gauge"
      viewBox="0 0 220 190"
      role="img"
      aria-label={t("gauge", { speed: kmh, gear: t("gear", { gear }) })}
    >
      <circle className="track-gauge-rail" {...arc(SWEEP_LENGTH)} />
      <circle className="track-gauge-value" {...arc(SWEEP_LENGTH * share)} />
      <text className="track-gauge-speed" x="110" y="118">
        {kmh}
      </text>
      <text className="track-gauge-unit" x="110" y="141">
        {t("unit")}
      </text>
      <text className="track-gauge-gear" x="110" y="180">
        {t("gear", { gear })}
      </text>
    </svg>
  );
}
