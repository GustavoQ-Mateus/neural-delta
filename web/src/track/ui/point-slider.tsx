"use client";

import * as Slider from "@radix-ui/react-slider";
import { useLocale, useTranslations } from "next-intl";
import { formatKilometers } from "../model/formats";
import { placeKeyAt } from "../model/interlagos";
import type { LapModel } from "../model/lap-model";
import { distanceOfStop } from "../model/lap-timing";
import { PERCENT, toKmh } from "../model/units";
import { useStop } from "./use-stop";

export function PointSlider({ model }: { model: LapModel }) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const stop = useStop(model);
  const sample = model.samples[stop % model.samples.length];
  const distance = distanceOfStop(model.samples, stop, model.length);
  const announcement = t("playback.announcement", {
    place: t(`place.${placeKeyAt(distance)}`),
    distance: formatKilometers(distance, locale),
    speed: Math.round(toKmh(sample.speed)),
    throttle: Math.round(sample.throttle * PERCENT),
    brake: sample.brake ? "on" : "off",
    gear: sample.gear,
    interpolated: sample.interpolated ? "yes" : "no",
  });

  return (
    <Slider.Root
      className="track-slider"
      min={0}
      max={model.samples.length}
      step={1}
      value={[stop]}
      onValueChange={([next]) => model.cursor.seek(distanceOfStop(model.samples, next, model.length))}
    >
      <Slider.Track className="track-slider-rail">
        <Slider.Range className="track-slider-range" />
      </Slider.Track>
      <Slider.Thumb className="track-slider-thumb" aria-label={t("playback.control")} aria-valuetext={announcement} />
    </Slider.Root>
  );
}
