"use client";

import { useTranslations } from "next-intl";
import type { ChartRow } from "../model/chart-data";
import { placeKeyAt } from "../model/interlagos";
import type { LineChartSpec } from "./chart-series";
import { DriverName } from "./driver-name";

export function ChartTooltip({ row, spec }: { row: ChartRow; spec: LineChartSpec }) {
  const t = useTranslations("Track");

  return (
    <div className="track-tooltip">
      <b>{t(`place.${placeKeyAt(row.distance)}`)}</b>
      {spec.series.map(({ key, driver }) => {
        const value = row[key];

        return (
          value !== null && (
            <div key={key}>
              {driver ? <DriverName id={driver} /> : <span>{t("data.difference")}</span>}
              <span>{spec.formatValue(value)}</span>
            </div>
          )
        );
      })}
    </div>
  );
}
