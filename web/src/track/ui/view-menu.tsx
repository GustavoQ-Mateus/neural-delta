"use client";

import { ChartLine, ListOrdered, Map as MapIcon } from "lucide-react";
import { useTranslations } from "next-intl";
import type { ViewKey } from "./views";

const VIEWS = [
  { key: "track", Icon: MapIcon },
  { key: "times", Icon: ListOrdered },
  { key: "data", Icon: ChartLine },
] as const;

type ViewMenuProps = {
  view: ViewKey;
  onView: (view: ViewKey) => void;
};

export function ViewMenu({ view, onView }: ViewMenuProps) {
  const t = useTranslations("Track.views");

  return (
    <nav className="track-views" aria-label={t("label")}>
      {VIEWS.map(({ key, Icon }) => (
        <button key={key} type="button" aria-current={key === view ? "page" : undefined} onClick={() => onView(key)}>
          <Icon aria-hidden="true" />
          {t(key)}
        </button>
      ))}
    </nav>
  );
}
