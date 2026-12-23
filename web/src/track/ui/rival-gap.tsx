"use client";

import { useLocale, useTranslations } from "next-intl";
import { DRIVER_IDS } from "../data/session-types";
import { formatGap } from "../model/formats";
import type { LapModel, Race } from "../model/lap-model";
import { DriverName } from "./driver-name";
import { useStoreValue } from "./use-store-value";

type RivalGapProps = {
  model: LapModel;
  race: Race;
  rival: number;
};

export function RivalGap({ model, race, rival }: RivalGapProps) {
  const t = useTranslations("Track.live");
  const locale = useLocale();
  const gap = useStoreValue(model.cursor.subscribe, () => formatGap(race.gapAt(rival, model.cursor.get()), locale));

  return (
    <p className="track-gap">
      <DriverName id={DRIVER_IDS[rival]} />
      <span>{t("atThisPoint")}</span>
      <b>{gap}</b>
    </p>
  );
}
