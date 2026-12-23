"use client";

import { useLocale, useTranslations } from "next-intl";
import { useMemo } from "react";
import { DRIVER_IDS, type DriverId } from "../data/session-types";
import { brakeRuns, chartRows, gapLimit, interpolatedRuns, speedScale, type ChartRow } from "../model/chart-data";
import { formatGap, formatSeconds } from "../model/formats";
import type { LapModel } from "../model/lap-model";
import { BrakeLanes } from "./brake-lanes";
import type { DistanceAxis, LineChartSpec, SeriesKey } from "./chart-series";
import { ChartSummary } from "./chart-summary";
import { DataLegend } from "./data-legend";
import { LinePlot } from "./line-plot";
import { SeekPlot } from "./seek-plot";

const AXIS_TICKS = [
  [415, "senna"],
  [1000, "backStraight"],
  [1500, "lake"],
  [2060, "horseshoe"],
  [2780, "duckBill"],
  [3265, "junction"],
  [3950, "straight"],
] as const;
const PEDAL_TICKS = [0, 50, 100];
const GEAR_TICKS = [1, 4, 8];
const GEAR_DOMAIN: [number, number] = [0, 8.4];
const CHART_KEYS = {
  speed: ["speed", "rivalSpeed"],
  gap: ["gap"],
  throttle: ["throttle", "rivalThrottle"],
  gear: ["gear", "rivalGear"],
} as const satisfies Record<string, readonly SeriesKey[]>;

export type DataPanelProps = {
  model: LapModel;
  rival: number;
};

export function DataPanel({ model, rival }: DataPanelProps) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const { race, samples, length } = model;
  const rivalId = race ? DRIVER_IDS[rival] : null;
  const drivers: DriverId[] = rivalId ? [DRIVER_IDS[0], rivalId] : [DRIVER_IDS[0]];

  const data = useMemo(() => {
    const other = race ? race.session.drivers[rival].lap.samples : null;
    const rows = chartRows(samples, other, race && ((distance) => race.gapAt(rival, distance)), length);
    const laps = other ? [samples, other] : [samples];

    return {
      rows,
      bands: interpolatedRuns(laps, length),
      lanes: laps.map((lap, index) => ({ driver: DRIVER_IDS[index === 0 ? 0 : rival], runs: brakeRuns(lap, length) })),
      speed: speedScale(rows.flatMap((row) => [row.speed, row.rivalSpeed ?? row.speed])),
      gap: gapLimit(rows.map((row) => row.gap)),
    };
  }, [race, rival, samples, length]);

  const axis = useMemo<DistanceAxis>(
    () => ({
      length,
      ticks: AXIS_TICKS.filter(([at]) => at < length).map(([at, key]) => ({ at, label: t(`ticks.${key}`) })),
    }),
    [length, t],
  );

  const specs = useMemo(() => {
    const seriesOf = (chart: keyof typeof CHART_KEYS) =>
      CHART_KEYS[chart].slice(0, chart === "gap" || rivalId ? 2 : 1).map((key, index) => ({
        key,
        driver: chart === "gap" ? null : index === 0 ? DRIVER_IDS[0] : rivalId,
        dashed: index > 0,
      }));
    const percent = (value: number) => t("data.percent", { value: Math.round(value) });
    const base = { step: false, difference: false };
    const limit = data.gap;
    const gapTick = (value: number) => t("data.seconds", { value: formatGap(value, locale) });

    return {
      speed: {
        ...base,
        series: seriesOf("speed"),
        ...data.speed,
        formatTick: String,
        formatValue: (value: number) => t("data.speedValue", { value: Math.round(value) }),
      },
      gap: {
        ...base,
        series: seriesOf("gap"),
        difference: true,
        domain: [-limit, limit],
        ticks: [-limit, 0, limit],
        formatTick: (value: number) => (value === 0 ? formatSeconds(0, locale).slice(0, 1) : gapTick(value)),
        formatValue: gapTick,
      },
      throttle: {
        ...base,
        series: seriesOf("throttle"),
        domain: [0, 100],
        ticks: PEDAL_TICKS,
        formatTick: percent,
        formatValue: percent,
      },
      gear: {
        ...base,
        series: seriesOf("gear"),
        step: true,
        domain: GEAR_DOMAIN,
        ticks: GEAR_TICKS,
        formatTick: (value: number) => t("data.gearTick", { gear: value }),
        formatValue: (value: number) => t("live.gear", { gear: value }),
      },
    } satisfies Record<keyof typeof CHART_KEYS, LineChartSpec>;
  }, [data, rivalId, locale, t]);

  const spoken = (values: (string | null)[]) =>
    drivers.map((id, index) => t("data.value", { driver: t("driver", { id }), value: values[index] ?? "" })).join(", ");
  const valuesOf = (spec: LineChartSpec) => (stop: number) => {
    const row: ChartRow = data.rows[stop];
    const values = spec.series.map(({ key }) => spec.formatValue(row[key] ?? 0));

    return spec.difference ? values[0] : spoken(values);
  };
  const brakeAt = (stop: number) =>
    spoken(
      data.lanes.map(({ runs }) => {
        const { distance } = data.rows[stop];

        return t(runs.some(([from, to]) => distance >= from && distance < to) ? "live.brakeOn" : "live.brakeOff");
      }),
    );

  const lineCard = (chart: keyof typeof CHART_KEYS, detail: string) => (
    <article key={chart} className="track-chart" data-chart={chart}>
      <header>
        <h2>{t(`data.${chart}`)}</h2>
        <p>{detail}</p>
      </header>
      <SeekPlot model={model} label={t(`data.${chart}`)}>
        {(size) => <LinePlot rows={data.rows} spec={specs[chart]} axis={axis} bands={data.bands} size={size} />}
      </SeekPlot>
      <ChartSummary model={model} chart={t(`data.${chart}`)} valuesAt={valuesOf(specs[chart])} />
    </article>
  );

  return (
    <>
      <DataLegend drivers={race ? drivers : []} interpolated={data.bands.length > 0} />
      <div className="track-charts" data-rival={rivalId !== null}>
        {lineCard("speed", t("data.speedDetail"))}
        {rivalId && lineCard("gap", t("data.gapDetail", { first: DRIVER_IDS[0], rival: rivalId }))}
        {lineCard("throttle", t("data.throttleDetail"))}
        <article className="track-chart" data-chart="brake">
          <header>
            <h2>{t("data.brake")}</h2>
            <p>{t("data.brakeDetail")}</p>
          </header>
          <SeekPlot model={model} label={t("data.brake")}>
            {() => <BrakeLanes lanes={data.lanes} axis={axis} bands={data.bands} named={race !== null} />}
          </SeekPlot>
          <ChartSummary model={model} chart={t("data.brake")} valuesAt={brakeAt} />
        </article>
        {lineCard("gear", t("data.gearDetail"))}
      </div>
    </>
  );
}
