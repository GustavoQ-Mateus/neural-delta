"use client";

import type { MouseEvent, ReactNode } from "react";
import { traceOf } from "../model/chart-data";
import type { Size } from "../model/map-projection";
import type { LapModel } from "../model/lap-model";
import { ChartCursor } from "./chart-cursor";
import { useElementSize } from "./use-element-size";

type SeekPlotProps = {
  model: LapModel;
  label: string;
  children: (size: Size) => ReactNode;
};

export function SeekPlot({ model: { cursor, length }, label, children }: SeekPlotProps) {
  const { ref, size } = useElementSize<HTMLDivElement>();

  function select(event: MouseEvent<HTMLDivElement>) {
    const x = event.clientX - event.currentTarget.getBoundingClientRect().left;
    cursor.seek(traceOf(length, size.width).distanceAt(x));
  }

  return (
    <div ref={ref} className="track-plot" role="img" aria-label={label} onClick={select}>
      {size.width > 0 && children(size)}
      <ChartCursor cursor={cursor} length={length} width={size.width} />
    </div>
  );
}
