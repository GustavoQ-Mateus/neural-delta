"use client";

import { useLocale, useTranslations } from "next-intl";
import type { Lap, Track } from "../data/lap-types";
import { formatDate, formatLapTime, formatSeconds } from "../model/formats";

export function LapFacts({ trackId, lap }: { trackId: Track["id"]; lap: Lap }) {
  const t = useTranslations("Track");
  const locale = useLocale();

  return (
    <section className="track-block">
      <h2 className="track-title-lap">{t(`track.${trackId}`)}</h2>
      <p>{t("lap.session", { session: t(`session.${lap.session}`), date: formatDate(lap.date, locale) })}</p>
      <p>{t(`compound.${lap.compound}`)}</p>
      <dl className="track-values">
        <div>
          <dt>{t("lap.time")}</dt>
          <dd className="track-lap-time">{formatLapTime(lap.lap_time, locale)}</dd>
        </div>
        {lap.sector_times.map((time, index) => (
          <div key={index}>
            <dt>{t("lap.sector", { number: index + 1 })}</dt>
            <dd>{t("lap.seconds", { value: formatSeconds(time, locale) })}</dd>
          </div>
        ))}
      </dl>
      <p className="track-note">{t("notes.measured")}</p>
    </section>
  );
}
