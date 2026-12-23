"use client";

import { useTranslations } from "next-intl";
import type { Credit } from "../data/lap-types";
import type { LapModel } from "../model/lap-model";

export function LapNotes({ model: { race }, credits }: { model: LapModel; credits: Credit[] }) {
  const t = useTranslations("Track.notes");
  const sentences = race
    ? (["colors", "measuredSession", "gaps", "measuredBoundaries", "approximate", "lateral", "calculated"] as const)
    : (["measured", "estimatedSectors", "approximate", "lateral", "calculated"] as const);
  const sources = new Map([...credits, ...(race?.session.credits ?? [])].map((credit) => [credit.url, credit]));

  return (
    <div className="track-notes">
      <p>{sentences.map((sentence) => t(sentence)).join(" ")}</p>
      <div className="track-credits">
        <span>{t("credits")}</span>
        <ul>
          {[...sources.values()].map((credit) => (
            <li key={credit.url}>
              <a href={credit.url} rel="noreferrer">
                {t("credit", { name: credit.name, license: credit.license })}
              </a>
            </li>
          ))}
        </ul>
        <span>{t("unofficial")}</span>
      </div>
    </div>
  );
}
