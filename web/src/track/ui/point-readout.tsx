"use client";

import { useLocale, useTranslations } from "next-intl";
import type { Sample } from "../data/lap-types";
import { formatKilometers } from "../model/formats";
import { toKmh } from "../model/units";

export function PointReadout({ sample }: { sample: Sample }) {
  const t = useTranslations("Track.readout");
  const locale = useLocale();
  const values: [string, string][] = [
    [t("distance"), t("distanceValue", { value: formatKilometers(sample.distance, locale) })],
    [t("speed"), t("speedValue", { value: Math.round(toKmh(sample.speed)) })],
    [t("throttle"), t("throttleValue", { value: Math.round(sample.throttle * 100) })],
    [t("brake"), sample.brake ? t("brakeOn") : t("brakeOff")],
    [t("gear"), sample.gear === 0 ? t("neutral") : String(sample.gear)],
  ];

  return (
    <section className="track-block">
      <h2 className="track-heading">{t("title")}</h2>
      <dl className="track-values">
        {values.map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      {sample.interpolated && <p className="track-note">{t("interpolated")}</p>}
    </section>
  );
}
