"use client";

import { useTranslations } from "next-intl";
import type { SessionProblem } from "../data/load-session";

const COMMAND = "neural-delta track export";

export function SessionNotice({ problem }: { problem: SessionProblem }) {
  const t = useTranslations("Track.sessionProblem");

  return (
    <div className="track-notice">
      <h2>{t(problem)}</h2>
      <p>{t("detail")}</p>
      <p>{t("command")}</p>
      <pre className="track-commands">
        <code>{COMMAND}</code>
      </pre>
    </div>
  );
}
