"use client";

import { useTranslations } from "next-intl";
import type { SessionProblem } from "../data/load-session";
import { EXPORT_COMMANDS } from "./export-commands";

export function SessionNotice({ problem }: { problem: SessionProblem }) {
  const t = useTranslations("Track.sessionProblem");

  return (
    <div className="track-notice">
      <h2>{t(problem)}</h2>
      <p>{t("detail")}</p>
      {problem === "unreachable" ? (
        <p>{t("reload")}</p>
      ) : (
        <>
          <p>{t("command")}</p>
          <pre className="track-commands">
            <code>{EXPORT_COMMANDS}</code>
          </pre>
        </>
      )}
    </div>
  );
}
