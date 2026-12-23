"use client";

import { useLocale, useTranslations } from "next-intl";
import { formatClock, formatLapTime } from "../model/formats";
import type { LapModel, Race } from "../model/lap-model";
import { useStoreValue } from "./use-store-value";

export function LapClock({ model: { race, lapTime } }: { model: LapModel }) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const total = formatLapTime(lapTime, locale);

  return (
    <p className="track-clock">
      {race ? <Elapsed race={race} lapTime={lapTime} /> : <span className="track-sr">{t("lapTime")}</span>}
      {race ? <span>{t("clockTotal", { total })}</span> : <b>{total}</b>}
    </p>
  );
}

function Elapsed({ race: { playback }, lapTime }: { race: Race; lapTime: number }) {
  const locale = useLocale();
  const elapsed = useStoreValue(playback.subscribe, () =>
    playback.get() < lapTime ? formatClock(playback.get(), locale) : formatLapTime(lapTime, locale),
  );

  return <b>{elapsed}</b>;
}
