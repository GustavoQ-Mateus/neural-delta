"use client";

import { useTranslations } from "next-intl";
import type { DriverId } from "../data/session-types";
import type { Run } from "../model/chart-data";
import { PERCENT } from "../model/units";
import type { Bands, DistanceAxis } from "./chart-series";

export type BrakeLane = { driver: DriverId; runs: Run[] };

type BrakeLanesProps = {
  lanes: BrakeLane[];
  axis: DistanceAxis;
  bands: Bands;
  named: boolean;
};

export function BrakeLanes({ lanes, axis, bands, named }: BrakeLanesProps) {
  const t = useTranslations("Track.data");
  const share = (distance: number) => `${(distance / axis.length) * PERCENT}%`;
  const stretch = ([from, to]: Run) => ({ left: share(from), width: share(to - from) });

  return (
    <>
      <div className="track-lanes">
        {lanes.map(({ driver, runs }) => (
          <div key={driver} className="track-lane" data-driver={driver}>
            {named && <b>{t("lane", { id: driver })}</b>}
            <div>
              {bands.map((band) => (
                <i key={band[0]} className="track-lane-band" style={stretch(band)} />
              ))}
              {runs.map((run) => (
                <i key={run[0]} style={stretch(run)} />
              ))}
            </div>
          </div>
        ))}
      </div>
      <div className="track-lane-ticks">
        {axis.ticks.map(({ at, label }) => (
          <span key={at} style={{ left: share(at) }}>
            {label}
          </span>
        ))}
      </div>
    </>
  );
}
