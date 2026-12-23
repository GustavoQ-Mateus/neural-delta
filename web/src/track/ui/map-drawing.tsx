"use client";

import { useTranslations } from "next-intl";
import { memo } from "react";
import { LABEL_SIZES, type MapScene } from "../model/map-scene";

type MapDrawingProps = {
  scene: MapScene;
  best: boolean[] | null;
};

export const MapDrawing = memo(function MapDrawing({ scene, best }: MapDrawingProps) {
  const t = useTranslations("Track");
  const { width, height } = LABEL_SIZES.sector;
  const standing = (number: number) => {
    if (!best) {
      return "unknown";
    }

    return best[number - 1] ? "best" : "slower";
  };

  return (
    <g>
      <path className="track-case" d={scene.road} />
      <path className="track-road" d={scene.road} />
      {scene.calculated && <path className="track-calculated" d={scene.calculated} />}
      <path className="track-finish" d={scene.finish} />
      {scene.sectorLines.map(({ number, path }) => (
        <g key={number}>
          {standing(number) === "slower" && <path className="track-sector-edge" d={path} />}
          <path className="track-sector-line" data-standing={standing(number)} d={path} />
        </g>
      ))}
      {scene.aeroLines.map((path) => (
        <path key={path} className="track-aero-line" d={path} />
      ))}
      {scene.overtake.map(({ key, tick, label: [x, y] }) => (
        <g key={key}>
          <path className="track-overtake-line" d={tick} />
          <text className="track-map-text" x={x} y={y}>
            {t(`map.${key}`)}
          </text>
        </g>
      ))}
      {scene.sectorTags.map(({ number, at: [x, y] }) => (
        <g
          key={number}
          className="track-sector-tag"
          data-standing={standing(number)}
          transform={`translate(${x} ${y})`}
        >
          <rect x={-width / 2} y={-height / 2} width={width} height={height} />
          <text>
            {t("map.sector", { number })}
            {standing(number) === "best" && ` ${t("bestMark")}`}
          </text>
        </g>
      ))}
      {scene.curves.map(({ number, at: [x, y] }) => (
        <text key={number} className="track-curve-number" x={x} y={y}>
          {number}
        </text>
      ))}
    </g>
  );
});
