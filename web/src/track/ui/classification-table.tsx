"use client";

import { useLocale, useTranslations } from "next-intl";
import type { SessionLaps } from "../data/session-types";
import { classificationOf, stintAxisOf } from "../model/classification";
import { formatGap, formatLapTime, formatSeconds } from "../model/formats";
import { PERCENT } from "../model/units";
import { DriverName } from "./driver-name";
import { StintBar } from "./stint-bar";

type ClassificationTableProps = {
  session: SessionLaps;
  rival: number;
  onRival: (rival: number) => void;
};

export function ClassificationTable({ session, rival, onRival }: ClassificationTableProps) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const rows = classificationOf(session);
  const axis = stintAxisOf(session.drivers);

  return (
    <table className="track-classification" role="table">
      <caption className="track-sr">{t("classification.caption", { count: rows.length })}</caption>
      <thead role="rowgroup">
        <tr role="row">
          <th scope="col" role="columnheader">
            <span className="track-sr">{t("classification.position")}</span>
          </th>
          {(["driver", "gap", "interval", "lap"] as const).map((column) => (
            <th key={column} scope="col" role="columnheader">
              {t(`classification.${column}`)}
            </th>
          ))}
          <th scope="col" role="columnheader">
            <span className="track-sr">{t("classification.tyres")}</span>
            <span className="track-axis" aria-hidden="true">
              {axis.ticks.map((tick) => (
                <span key={tick} style={{ left: `${(tick / axis.max) * PERCENT}%` }}>
                  {tick}
                </span>
              ))}
            </span>
          </th>
          {rows[0].sectors.map((_, sector) => (
            <th key={sector} scope="col" role="columnheader">
              {t("live.sector", { number: sector + 1 })}
            </th>
          ))}
        </tr>
      </thead>
      <tbody role="rowgroup">
        {rows.map((row, index) => (
          <tr
            key={row.id}
            role="row"
            data-selected={index === rival || undefined}
            onClick={index > 0 ? () => onRival(index) : undefined}
          >
            <td role="cell">{row.position}</td>
            <th scope="row" role="rowheader">
              {index > 0 ? (
                <button type="button" aria-pressed={index === rival}>
                  <DriverName id={row.id} />
                </button>
              ) : (
                <DriverName id={row.id} />
              )}
            </th>
            <td role="cell">{row.gap === null ? t("classification.leader") : formatGap(row.gap, locale)}</td>
            <td role="cell">{row.interval !== null && formatGap(row.interval, locale)}</td>
            <td role="cell">{formatLapTime(row.lapTime, locale)}</td>
            <td role="cell">
              <StintBar row={row} axisMax={axis.max} />
            </td>
            {row.sectors.map((time, sector) => (
              <td key={sector} role="cell">
                <span className="track-time" data-best={row.best[sector] || undefined}>
                  {formatSeconds(time, locale)}
                  {row.best[sector] && <span className="track-mark">{t("bestMark")}</span>}
                  {row.best[sector] && <span className="track-sr">{t("best")}</span>}
                </span>
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
