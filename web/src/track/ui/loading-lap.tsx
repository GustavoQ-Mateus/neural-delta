"use client";

import { useTranslations } from "next-intl";

const PANEL_BLOCKS = ["facts", "readout", "notes"];

export function LoadingLap() {
  const t = useTranslations("Track");

  return (
    <div className="track-body" aria-busy="true">
      <div className="track-stage track-stage-loading">
        <p role="status">{t("loading")}</p>
      </div>
      <div className="track-panel" aria-hidden="true">
        {PANEL_BLOCKS.map((block) => (
          <div key={block} className={`track-placeholder track-placeholder-${block}`} />
        ))}
      </div>
    </div>
  );
}
