"use client";

import { useTranslations } from "next-intl";
import type { DriverId } from "../data/session-types";
import { DriverName } from "./driver-name";

type DataLegendProps = {
  drivers: DriverId[];
  interpolated: boolean;
};

export function DataLegend({ drivers, interpolated }: DataLegendProps) {
  const t = useTranslations("Track.data");

  return (
    <ul className="track-data-legend" aria-label={t("legend")}>
      {drivers.map((id, index) => (
        <li key={id}>
          <i className="track-line-sample" data-driver={id} data-dashed={index > 0 || undefined} aria-hidden="true" />
          <DriverName id={id} />
          <span className="track-sr">{t(index > 0 ? "dashedLine" : "solidLine")}</span>
        </li>
      ))}
      {interpolated && (
        <li>
          <i className="track-band-sample" aria-hidden="true" />
          {t("interpolated")}
        </li>
      )}
    </ul>
  );
}
