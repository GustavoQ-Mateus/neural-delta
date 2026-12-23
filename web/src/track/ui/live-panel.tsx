"use client";

import { useTranslations } from "next-intl";
import { DRIVER_IDS } from "../data/session-types";
import { placeKeyAt } from "../model/interlagos";
import type { LapModel } from "../model/lap-model";
import { distanceOfStop } from "../model/lap-timing";
import { PERCENT } from "../model/units";
import { DriverName } from "./driver-name";
import { RivalGap } from "./rival-gap";
import { SectorTimers } from "./sector-timers";
import { SpeedGauge } from "./speed-gauge";
import { useStop } from "./use-stop";

type LivePanelProps = {
  model: LapModel;
  best: boolean[] | null;
  rival: number;
};

export function LivePanel({ model, best, rival }: LivePanelProps) {
  const t = useTranslations("Track");
  const stop = useStop(model);
  const sample = model.samples[stop % model.samples.length];
  const distance = distanceOfStop(model.samples, stop, model.length);
  const throttle = Math.round(sample.throttle * PERCENT);

  return (
    <div className="track-live">
      <div className="track-live-title">
        <h2>{t(`place.${placeKeyAt(distance)}`)}</h2>
        {model.race && <DriverName id={DRIVER_IDS[0]} />}
      </div>
      <SpeedGauge speed={sample.speed} gear={sample.gear} />
      <dl className="track-pedals">
        <div>
          <dt>{t("live.throttle")}</dt>
          <dd>{t("live.throttleValue", { value: throttle })}</dd>
          <dd className="track-meter" aria-hidden="true">
            <i style={{ transform: `scaleX(${sample.throttle})` }} />
          </dd>
        </div>
        <div>
          <dt>{t("live.brake")}</dt>
          <dd>{sample.brake ? t("live.brakeOn") : t("live.brakeOff")}</dd>
          <dd className="track-meter" aria-hidden="true">
            <i style={{ transform: `scaleX(${Number(sample.brake)})` }} />
          </dd>
        </div>
      </dl>
      <SectorTimers model={model} best={best} />
      {model.race && <RivalGap model={model} race={model.race} rival={rival} />}
    </div>
  );
}
