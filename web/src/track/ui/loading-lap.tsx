"use client";

import { useTranslations } from "next-intl";

export function LoadingLap() {
  const t = useTranslations("Track");

  return (
    <div className="track-message" aria-busy="true">
      <p role="status">{t("loading")}</p>
      <div className="track-placeholder" aria-hidden="true" />
    </div>
  );
}
