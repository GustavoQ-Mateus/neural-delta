"use client";

import { useTranslations } from "next-intl";
import type { LapModel } from "../model/lap-model";
import { useStop } from "./use-stop";

type ChartSummaryProps = {
  model: LapModel;
  chart: string;
  valuesAt: (stop: number) => string;
};

export function ChartSummary({ model, chart, valuesAt }: ChartSummaryProps) {
  const t = useTranslations("Track.data");
  const stop = useStop(model);

  return <p className="track-sr">{t("summary", { chart, values: valuesAt(stop) })}</p>;
}
