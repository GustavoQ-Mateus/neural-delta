"use client";

import { useTranslations } from "next-intl";
import { useEffect, useMemo, useRef, type MouseEvent } from "react";
import type { Track } from "../data/lap-types";
import { DRIVER_IDS } from "../data/session-types";
import type { LapModel } from "../model/lap-model";
import { boundsOf, fitProjection } from "../model/map-projection";
import { buildMapScene, type MapLayers } from "../model/map-scene";
import { nearestDistance, placeAt } from "../model/track-path";
import { MapDrawing } from "./map-drawing";
import { useElementSize } from "./use-element-size";

const MAP_PADDING = 44;
const CLICK_REACH = 40;
const REFERENCE_RADIUS = 10;
const RIVAL_RADIUS = 7;

type TrackMapProps = {
  track: Track;
  model: LapModel;
  layers: MapLayers;
  best: boolean[] | null;
  rival: number;
};

export function TrackMap({ track, model, layers, best, rival }: TrackMapProps) {
  const t = useTranslations("Track");
  const { ref, size } = useElementSize<HTMLDivElement>();
  const referenceDot = useRef<SVGCircleElement>(null);
  const rivalDot = useRef<SVGCircleElement>(null);
  const bounds = useMemo(() => boundsOf([track.centerline]), [track]);
  const projection = useMemo(() => fitProjection(bounds, size, MAP_PADDING), [bounds, size]);
  const scene = useMemo(
    () => buildMapScene(track, model.sectors, projection, size, layers),
    [track, model, projection, size, layers],
  );

  useEffect(() => {
    const move = (dot: SVGCircleElement | null, distance: number) => {
      const [x, y] = projection.toScreen(placeAt(track, distance).point);
      dot?.setAttribute("transform", `translate(${x} ${y})`);
    };
    const update = () => {
      move(referenceDot.current, model.cursor.get());
      if (model.race) {
        move(rivalDot.current, model.race.distanceOf(rival));
      }
    };
    update();

    return model.cursor.subscribe(update);
  }, [track, model, projection, rival, size]);

  function select(event: MouseEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const pointer = [event.clientX - box.left, event.clientY - box.top];
    const distance = nearestDistance(track, projection.toWorld(pointer));
    const [x, y] = projection.toScreen(placeAt(track, distance).point);
    if (Math.hypot(x - pointer[0], y - pointer[1]) <= CLICK_REACH) {
      model.cursor.seek(distance);
    }
  }

  return (
    <div ref={ref} className="track-map">
      {size.width > 0 && (
        <svg
          width={size.width}
          height={size.height}
          role="img"
          aria-label={t("map.label", { track: t(`track.${track.id}`) })}
          onClick={select}
        >
          <MapDrawing scene={scene} best={best} />
          {model.race && (
            <circle ref={rivalDot} className="track-dot" data-driver={DRIVER_IDS[rival]} r={RIVAL_RADIUS} />
          )}
          <circle ref={referenceDot} className="track-dot" data-driver={DRIVER_IDS[0]} r={REFERENCE_RADIUS} />
        </svg>
      )}
    </div>
  );
}
