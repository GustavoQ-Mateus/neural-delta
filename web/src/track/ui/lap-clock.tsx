"use client";

import { useLocale, useTranslations } from "next-intl";
import { formatLapTime } from "../model/formats";
import type { LapModel } from "../model/lap-model";
import { ElapsedTime } from "./elapsed-time";

export function LapClock({ model: { race, lapTime } }: { model: LapModel }) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const total = formatLapTime(lapTime, locale);

  return (
    <p className="track-clock">
      {race ? (
        <>
          <ElapsedTime playback={race.playback} lapTime={lapTime} />
          <span>{t("clockTotal", { total })}</span>
        </>
      ) : (
        <>
          <span className="track-sr">{t("lapTime")}</span>
          <b>{total}</b>
        </>
      )}
    </p>
  );
}
