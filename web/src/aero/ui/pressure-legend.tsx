"use client";

import { useFormatter, useTranslations } from "next-intl";
import type { PressureMap } from "../data/scene-types";
import { bandsInRange, openEndedBands, pressureBandEdges } from "../model/color-bands";
import { PRESSURE_TOKENS } from "../scene/scene-palette";
import { BandScale } from "./band-scale";
import { IllustrationBadge } from "./illustration-badge";

export function PressureLegend({ pressureMap }: { pressureMap: PressureMap }) {
  const t = useTranslations("Aero.pressure");
  const format = useFormatter();
  const edges = pressureBandEdges(pressureMap.minimum, pressureMap.maximum);
  const value = (edge?: number) => format.number(Number(edge), { maximumFractionDigits: 2 });
  const listed = bandsInRange(edges, pressureMap.minimum, pressureMap.maximum);
  const bands = openEndedBands(edges, listed).map(({ band, from, to }) => {
    const token = PRESSURE_TOKENS[band];
    if (from === undefined) {
      return { token, label: t("below", { value: value(to) }) };
    }
    if (to === undefined) {
      return { token, label: t("above", { value: value(from) }) };
    }

    return { token, label: t("between", { from: value(from), to: value(to) }) };
  });

  return (
    <section className="aero-block">
      <h2 className="aero-heading">
        {t("title")} {pressureMap.origin === "illustration" && <IllustrationBadge />}
      </h2>
      <p className="aero-note">{t("unit")}</p>
      <BandScale bands={bands} />
      <p className="aero-note">{t("meaning")}</p>
    </section>
  );
}
