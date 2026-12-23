"use client";

import { useLocale, useTranslations } from "next-intl";
import { formatClock, formatSeconds } from "../model/formats";
import type { LapModel } from "../model/lap-model";
import { sectorProgress } from "../model/sector-split";
import { useStoreValue } from "./use-store-value";

const TENTHS_PER_SECOND = 10;

type SectorTimersProps = {
  model: LapModel;
  best: boolean[] | null;
};

export function SectorTimers({ model, best }: SectorTimersProps) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const { race, cursor, sectors, sectorTimes, lapTime } = model;
  const spent = useStoreValue(cursor.subscribe, () => {
    const times = race
      ? sectorProgress(sectorTimes, Math.min(race.playback.get(), lapTime))
      : sectors.map(({ from, to }, index) => {
          const share = Math.min(1, Math.max(0, (cursor.get() - from) / (to - from)));

          return share * sectorTimes[index];
        });

    return times.map((time, index) => inTenths(time, sectorTimes[index])).join(" ");
  });

  return (
    <dl className="track-sectors">
      {spent.split(" ").map((value, index) => {
        const elapsed = Number(value);
        const done = elapsed >= sectorTimes[index];
        const standing = done && best ? (best[index] ? "best" : "slower") : "unknown";
        const shown = !race || done ? formatSeconds(sectorTimes[index], locale) : formatClock(elapsed, locale);

        return (
          <div key={index} data-standing={standing}>
            <dt>{t("live.sector", { number: index + 1 })}</dt>
            <dd>
              {shown}
              {standing === "best" && <span className="track-mark">{t("bestMark")}</span>}
              {standing === "best" && <span className="track-sr">{t("best")}</span>}
            </dd>
            <dd className="track-meter" aria-hidden="true">
              <i style={{ transform: `scaleX(${elapsed / sectorTimes[index]})` }} />
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

function inTenths(time: number, whole: number): number {
  return time >= whole ? whole : Math.floor(time * TENTHS_PER_SECOND) / TENTHS_PER_SECOND;
}
