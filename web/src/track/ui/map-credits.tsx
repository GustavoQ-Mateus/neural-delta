"use client";

import { useTranslations } from "next-intl";
import type { Credit } from "../data/lap-types";

export function MapCredits({ credits }: { credits: Credit[] }) {
  const t = useTranslations("Track");

  return (
    <div className="track-credits">
      <span>{t("credits")}</span>
      <ul>
        {credits.map((credit) => (
          <li key={credit.url}>
            <a href={credit.url} rel="noreferrer">
              {t("credit", { name: credit.name, license: credit.license })}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
