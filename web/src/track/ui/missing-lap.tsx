"use client";

import { useTranslations } from "next-intl";
import { EXPORT_COMMANDS } from "./export-commands";

export function MissingLap() {
  const t = useTranslations("Track.missing");

  return (
    <div className="track-message">
      <h2>{t("title")}</h2>
      <p>{t("detail")}</p>
      <p>{t("commands")}</p>
      <pre className="track-commands">
        <code>{EXPORT_COMMANDS}</code>
      </pre>
    </div>
  );
}
