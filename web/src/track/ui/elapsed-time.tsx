"use client";

import { useLocale } from "next-intl";
import { formatClock, formatLapTime } from "../model/formats";
import type { Playback } from "../model/playback";
import { useStoreValue } from "./use-store-value";

export function ElapsedTime({ playback, lapTime }: { playback: Playback; lapTime: number }) {
  const locale = useLocale();
  const elapsed = useStoreValue(playback.subscribe, () =>
    playback.get() < lapTime ? formatClock(playback.get(), locale) : formatLapTime(lapTime, locale),
  );

  return <b>{elapsed}</b>;
}
