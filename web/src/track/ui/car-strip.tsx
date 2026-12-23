"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef } from "react";
import type { Race } from "../model/lap-model";
import { labelPositions } from "../model/strip-labels";
import { useElementSize } from "./use-element-size";

const WINDOW_METERS = 100;
const LABEL_GAP_SHARE = 0.8;

export function CarStrip({ race, rival }: { race: Race; rival: number }) {
  const t = useTranslations("Track.playback");
  const cars = useRef<(HTMLDivElement | null)[]>([]);
  const { drivers } = race.session;

  const { ref, size } = useElementSize<HTMLDivElement>();

  useEffect(() => {
    const labelGap = (cars.current[0]?.querySelector("b")?.offsetWidth ?? 0) * LABEL_GAP_SHARE;
    const update = () => {
      const distances = drivers.map((_, index) => race.distanceOf(index));
      const lead = Math.max(...distances);
      const ordered = distances
        .map((distance, index) => ({ at: Math.max(0, 1 - (lead - distance) / WINDOW_METERS) * size.width, index }))
        .sort((ahead, behind) => behind.at - ahead.at);
      const labels = labelPositions(
        ordered.map(({ at }) => at),
        labelGap,
      );
      ordered.forEach(({ at, index }, rank) => {
        const car = cars.current[index];
        if (car) {
          car.style.transform = `translateX(${at}px)`;
          car.style.setProperty("--label-shift", `${labels[rank] - at}px`);
          car.dataset.below = String(rank % 2 === 1);
        }
      });
    };
    update();

    return race.playback.subscribe(update);
  }, [race, drivers, size]);

  return (
    <div ref={ref} className="track-strip" role="img" aria-label={t("strip")}>
      {drivers.map(({ id }, index) => (
        <div
          key={id}
          ref={(element) => void (cars.current[index] = element)}
          className="track-car"
          data-driver={id}
          data-front={index === 0 ? "reference" : index === rival ? "rival" : undefined}
        >
          <b>{id}</b>
          <i />
        </div>
      ))}
      <small>{t("behind", { meters: WINDOW_METERS })}</small>
    </div>
  );
}
