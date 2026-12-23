"use client";

import { useEffect, useRef } from "react";
import { traceOf } from "../model/chart-data";
import type { Cursor } from "../model/playback";

type ChartCursorProps = {
  cursor: Cursor;
  length: number;
  width: number;
};

export function ChartCursor({ cursor, length, width }: ChartCursorProps) {
  const line = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const { xOf } = traceOf(length, width);
    const update = () => {
      if (line.current) {
        line.current.style.transform = `translateX(${xOf(cursor.get())}px)`;
      }
    };
    update();

    return cursor.subscribe(update);
  }, [cursor, length, width]);

  return <div ref={line} className="track-cursor" aria-hidden="true" />;
}
