"use client";

import { useTranslations } from "next-intl";
import type { StintCompound } from "../data/session-types";
import { TyreMark } from "./tyre-mark";

export function TyreLegend({ compounds }: { compounds: StintCompound[] }) {
  const t = useTranslations("Track");

  return (
    <ul className="track-legend">
      {compounds.map((compound) => (
        <li key={compound}>
          <TyreMark compound={compound} />
          {t(`tyre.${compound}`)}
        </li>
      ))}
      <li>
        <i className="track-best-lap" aria-hidden="true" />
        {t("classification.bestLegend")}
      </li>
      <li>{t("classification.ageLegend")}</li>
    </ul>
  );
}
