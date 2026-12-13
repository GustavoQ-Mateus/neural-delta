"use client";

import { useFormatter, useTranslations } from "next-intl";
import type { Forces } from "../model/force-curve";

const FORCES = ["downforce", "drag"] as const;

export function ForceReadout({ forces }: { forces: Forces }) {
  const t = useTranslations("Aero.forces");
  const format = useFormatter();

  return (
    <section className="aero-block">
      <h2 className="aero-heading">{t("title")}</h2>
      <dl className="aero-forces" aria-live="polite" aria-atomic="true">
        {FORCES.map((force) => (
          <div key={force}>
            <dt>{t(force)}</dt>
            <dd>{t("newtons", { value: format.number(forces[force], { maximumFractionDigits: 0 }) })}</dd>
          </div>
        ))}
      </dl>
      {forces.downforce < 0 && <p className="aero-note">{t("lifting")}</p>}
      <p className="aero-note">{t("arrows")}</p>
    </section>
  );
}
