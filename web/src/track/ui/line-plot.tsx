"use client";

import { memo } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PLOT_LEFT, PLOT_RIGHT, type ChartRow } from "../model/chart-data";
import type { Size } from "../model/map-projection";
import type { Bands, DistanceAxis, LineChartSpec } from "./chart-series";
import { ChartTooltip } from "./chart-tooltip";
import { useDismissal } from "./use-dismissal";

export const PLOT_TOP = 8;
export const AXIS_HEIGHT = 26;

const NARROW_PLOT = 560;

type LinePlotProps = {
  rows: ChartRow[];
  spec: LineChartSpec;
  axis: DistanceAxis;
  bands: Bands;
  size: Size;
};

export const LinePlot = memo(function LinePlot({ rows, spec, axis, bands, size }: LinePlotProps) {
  const ticks = axis.ticks.filter((_, index) => size.width > NARROW_PLOT || index % 2 === 0);
  const tick = { fill: "var(--track-muted)", fontSize: 12 };
  const still = { dot: false, activeDot: false, isAnimationActive: false } as const;
  const tooltip = useDismissal();

  return (
    <ComposedChart
      width={size.width}
      height={size.height}
      data={rows}
      margin={{ top: PLOT_TOP, right: PLOT_RIGHT, left: 0, bottom: 0 }}
      accessibilityLayer={false}
      onMouseMove={tooltip.restore}
      onTouchStart={tooltip.restore}
    >
      {bands.map(([from, to]) => (
        <ReferenceArea key={from} x1={from} x2={to} fill="var(--track-case)" fillOpacity={0.7} stroke="none" />
      ))}
      <CartesianGrid vertical={false} stroke="var(--track-soft)" />
      <XAxis
        type="number"
        dataKey="distance"
        domain={[0, axis.length]}
        ticks={ticks.map(({ at }) => at)}
        tickFormatter={(at: number) => ticks.find((candidate) => candidate.at === at)?.label ?? ""}
        interval={0}
        height={AXIS_HEIGHT}
        axisLine={false}
        tickLine={false}
        tick={tick}
      />
      <YAxis
        type="number"
        domain={spec.domain}
        ticks={spec.ticks}
        tickFormatter={spec.formatTick}
        width={PLOT_LEFT}
        axisLine={false}
        tickLine={false}
        tick={tick}
      />
      {spec.difference && (
        <Area
          {...still}
          dataKey={(row: ChartRow) => Math.max(0, row.gap ?? 0)}
          baseValue={0}
          stroke="none"
          fill="var(--track-muted)"
          fillOpacity={0.28}
          tooltipType="none"
        />
      )}
      {spec.difference && (
        <Area
          {...still}
          dataKey={(row: ChartRow) => Math.min(0, row.gap ?? 0)}
          baseValue={0}
          stroke="none"
          fill="var(--track-muted)"
          fillOpacity={0.28}
          tooltipType="none"
        />
      )}
      {spec.difference && <ReferenceLine y={0} stroke="var(--track-muted)" />}
      {spec.series.map(({ key, driver, dashed }) => (
        <Line
          {...still}
          key={key}
          type={spec.step ? "stepAfter" : "linear"}
          dataKey={key}
          stroke={driver ? `var(--track-driver-${driver.toLowerCase()})` : "var(--color-ink)"}
          strokeWidth={dashed ? 2 : 2.5}
          strokeDasharray={dashed ? "6 4" : undefined}
        />
      ))}
      <Tooltip
        active={tooltip.dismissed ? false : undefined}
        isAnimationActive={false}
        cursor={{ stroke: "var(--track-muted)", strokeWidth: 1 }}
        content={({ active, payload }) =>
          active && payload?.length ? <ChartTooltip row={payload[0].payload as ChartRow} spec={spec} /> : null
        }
      />
    </ComposedChart>
  );
});
