"use client";

import { useLocale, useTranslations } from "next-intl";
import type { SessionLaps } from "../data/session-types";
import { formatGap, formatLapTime, formatSeconds } from "../model/formats";
import { sessionBestSectors } from "../model/sector-split";
import { DriverName } from "./driver-name";

type TimingTableProps = {
  session: SessionLaps;
  rival: number;
  onRival: (rival: number) => void;
};

export function TimingTable({ session, rival, onRival }: TimingTableProps) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const [first] = session.drivers;

  return (
    <table className="track-table">
      <caption className="track-sr">{t("table.caption", { count: session.drivers.length })}</caption>
      <thead>
        <tr>
          <th scope="col">
            <span className="track-sr">{t("table.position")}</span>
          </th>
          <th scope="col">{t("table.driver")}</th>
          <th scope="col">{t("table.gap")}</th>
          {first.lap.sector_times.map((_, sector) => (
            <th key={sector} scope="col">
              {t("live.sector", { number: sector + 1 })}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {session.drivers.map(({ id, lap }, index) => {
          const best = sessionBestSectors(lap.sector_times, session.session);

          return (
            <tr
              key={id}
              data-selected={index === rival || undefined}
              onClick={index > 0 ? () => onRival(index) : undefined}
            >
              <td>{index + 1}</td>
              <th scope="row">
                {index > 0 ? (
                  <button type="button" aria-pressed={index === rival}>
                    <DriverName id={id} />
                  </button>
                ) : (
                  <DriverName id={id} />
                )}
              </th>
              <td>
                {index === 0
                  ? formatLapTime(lap.lap_time, locale)
                  : formatGap(lap.lap_time - first.lap.lap_time, locale)}
              </td>
              {lap.sector_times.map((time, sector) => (
                <td key={sector}>
                  <span className="track-time" data-best={best[sector] || undefined}>
                    {formatSeconds(time, locale)}
                    {best[sector] && <span className="track-mark">{t("bestMark")}</span>}
                    {best[sector] && <span className="track-sr">{t("best")}</span>}
                  </span>
                </td>
              ))}
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
