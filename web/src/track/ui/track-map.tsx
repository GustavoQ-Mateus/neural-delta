"use client";

import { useTranslations } from "next-intl";
import { useMemo, type PointerEvent } from "react";
import type { Point, Track } from "../data/lap-types";
import { outwardNormal, outwardSide, unit } from "../model/map-geometry";
import { boundsOf, fitProjection, scaleBarMeters, svgPath } from "../model/map-projection";
import { nearestDistance, placeAt } from "../model/track-path";
import { useElementSize } from "./use-element-size";

const MAP_PADDING = 32;
const DOT_RADIUS = 7;
const FINISH_HALF_LENGTH = 11;
const ARROW_DISTANCE = 24;
const ARROW_OFFSET = 18;
const ARROW_SIZE = 6;
const SCALE_BAR_SHARE = 0.25;
const SCALE_BAR_MARGIN = 12;
const SCALE_BAR_TICK = 4;

type TrackMapProps = {
  track: Track;
  distance: number;
  onSelect: (distance: number) => void;
};

export function TrackMap({ track, distance, onSelect }: TrackMapProps) {
  const t = useTranslations("Track");
  const { ref, size } = useElementSize<HTMLDivElement>();
  const bounds = useMemo(() => boundsOf([track.centerline, track.left_boundary, track.right_boundary]), [track]);
  const projection = useMemo(() => fitProjection(bounds, size, MAP_PADDING), [bounds, size]);
  const side = useMemo(() => outwardSide(track.centerline.map(projection.toScreen)), [track, projection]);
  const identity = { ...projection, toScreen: (point: Point) => point };

  const onScreen = (at: number) => {
    const { point, heading } = placeAt(track, at);
    const forward = unit([heading[0], -heading[1]]);

    return { point: projection.toScreen(point), forward, outward: outwardNormal(forward, side) };
  };
  const finishPath = () => {
    const { point, outward } = onScreen(0);
    const end = (sign: number): Point => [
      point[0] + sign * FINISH_HALF_LENGTH * outward[0],
      point[1] + sign * FINISH_HALF_LENGTH * outward[1],
    ];

    return svgPath([end(1), end(-1)], identity, false);
  };
  const directionPath = () => {
    const { point, forward, outward } = onScreen(ARROW_DISTANCE / projection.scale);
    const corner = (ahead: number, sideways: number): Point => [
      point[0] + outward[0] * ARROW_OFFSET + forward[0] * ahead - forward[1] * sideways,
      point[1] + outward[1] * ARROW_OFFSET + forward[1] * ahead + forward[0] * sideways,
    ];

    return svgPath([corner(-ARROW_SIZE, -ARROW_SIZE), corner(0, 0), corner(-ARROW_SIZE, ARROW_SIZE)], identity, false);
  };

  function select(event: PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const point = projection.toWorld([event.clientX - box.left, event.clientY - box.top]);
    onSelect(nearestDistance(track, point));
  }

  function drawing() {
    const [dotX, dotY] = onScreen(distance).point;
    const meters = scaleBarMeters(projection.scale, size.width * SCALE_BAR_SHARE);
    const right = SCALE_BAR_MARGIN + meters * projection.scale;
    const base = size.height - SCALE_BAR_MARGIN;

    return (
      <svg
        width={size.width}
        height={size.height}
        role="img"
        aria-label={t("map.label", { track: t(`track.${track.id}`) })}
        onPointerDown={select}
        onPointerMove={select}
      >
        <path className="track-centerline" d={svgPath(track.centerline, projection, true)} />
        <path className="track-edge" d={svgPath(track.left_boundary, projection, true)} />
        <path className="track-edge" d={svgPath(track.right_boundary, projection, true)} />
        <path className="track-finish" d={finishPath()} />
        <path className="track-direction" d={directionPath()} />
        <path
          className="track-scale"
          d={`M${SCALE_BAR_MARGIN} ${base - SCALE_BAR_TICK}V${base}H${right}V${base - SCALE_BAR_TICK}`}
        />
        <text className="track-scale-text" x={SCALE_BAR_MARGIN} y={base - 2 * SCALE_BAR_TICK}>
          {t("map.scale", { meters })}
        </text>
        <circle className="track-dot" cx={dotX} cy={dotY} r={DOT_RADIUS} />
      </svg>
    );
  }

  return (
    <div ref={ref} className="track-map">
      {size.width > 0 && drawing()}
    </div>
  );
}
