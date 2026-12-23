"use client";

import { useTranslations } from "next-intl";

const COMMANDS = ["neural-delta data fetch interlagos-2026", "neural-delta track export"];

export function MissingLap() {
  const t = useTranslations("Track.missing");

  return (
    <div className="track-message">
      <h2>{t("title")}</h2>
      <p>{t("detail")}</p>
      <p>{t("commands")}</p>
      <pre className="track-commands">
        <code>{COMMANDS.join("\n")}</code>
      </pre>
    </div>
  );
}
