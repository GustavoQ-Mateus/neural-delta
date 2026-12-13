"use client";

import { useTranslations } from "next-intl";

const PANEL_BLOCKS = ["mode", "speed", "forces", "flow", "pressure"];

export function LoadingScene() {
  const t = useTranslations("Aero");

  return (
    <div className="aero-body" aria-busy="true">
      <div className="aero-stage aero-stage-loading">
        <p role="status">{t("loading")}</p>
      </div>
      <div className="aero-panel" aria-hidden="true">
        {PANEL_BLOCKS.map((block) => (
          <div key={block} className={`aero-placeholder aero-placeholder-${block}`} />
        ))}
      </div>
    </div>
  );
}
