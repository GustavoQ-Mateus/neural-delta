"use client";

import { useTranslations } from "next-intl";
import type { SceneProblem } from "../data/load-scene";

type LoadErrorProps = {
  problem: SceneProblem | "webgl";
  onRetry?: () => void;
};

export function LoadError({ problem, onRetry }: LoadErrorProps) {
  const t = useTranslations("Aero");

  return (
    <div className="aero-message" role="alert">
      <h2>{t(`error.${problem}.title`)}</h2>
      <p>{t(`error.${problem}.detail`)}</p>
      {onRetry && (
        <button type="button" className="aero-button" onClick={onRetry}>
          {t("retry")}
        </button>
      )}
    </div>
  );
}
