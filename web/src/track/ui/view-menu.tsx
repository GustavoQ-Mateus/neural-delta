"use client";

import { ChartLine, ListOrdered, Map as MapIcon } from "lucide-react";
import { useTranslations } from "next-intl";

const VIEWS = [
  { key: "pista", Icon: MapIcon, built: true },
  { key: "tempos", Icon: ListOrdered, built: false },
  { key: "dados", Icon: ChartLine, built: false },
] as const;

export function ViewMenu() {
  const t = useTranslations("Track.views");

  return (
    <nav className="track-views" aria-label={t("label")}>
      {VIEWS.map(({ key, Icon, built }) => (
        <button key={key} type="button" aria-current={built ? "page" : undefined} disabled={!built}>
          <Icon aria-hidden="true" />
          {t(key)}
        </button>
      ))}
    </nav>
  );
}
