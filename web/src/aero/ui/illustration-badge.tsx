"use client";

import { useTranslations } from "next-intl";

export function IllustrationBadge() {
  const t = useTranslations("Aero");

  return <em className="aero-badge">{t("illustration.badge")}</em>;
}
