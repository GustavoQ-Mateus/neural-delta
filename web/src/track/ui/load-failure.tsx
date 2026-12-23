"use client";

import { useTranslations } from "next-intl";
import type { LapProblem } from "../data/load-lap";

type LoadFailureProps = {
  problem: Exclude<LapProblem, "missing">;
  onRetry: () => void;
};

export function LoadFailure({ problem, onRetry }: LoadFailureProps) {
  const t = useTranslations("Track");

  return (
    <div className="track-message" role="alert">
      <h2>{t(`error.${problem}.title`)}</h2>
      <p>{t(`error.${problem}.detail`)}</p>
      <button type="button" className="track-button" onClick={onRetry}>
        {t("retry")}
      </button>
    </div>
  );
}
