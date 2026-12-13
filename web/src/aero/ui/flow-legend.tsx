"use client";

import { useFormatter, useTranslations } from "next-intl";
import { VELOCITY_BAND_EDGES } from "../model/color-bands";
import { FLOW_TOKENS } from "../scene/scene-palette";
import { SLOW_MOTION_FACTOR } from "../scene/streamlines";
import { BandScale } from "./band-scale";
import { IllustrationBadge } from "./illustration-badge";

type FlowLegendProps = {
  illustration: boolean;
  animated: boolean;
};

export function FlowLegend({ illustration, animated }: FlowLegendProps) {
  const t = useTranslations("Aero.flow");
  const format = useFormatter();
  const percent = (ratio: number) => format.number(ratio, { style: "percent" });
  const bands = FLOW_TOKENS.map((token, band) => {
    const from = VELOCITY_BAND_EDGES[band - 1];
    const to = VELOCITY_BAND_EDGES[band];
    if (from === undefined) {
      return { token, label: t("below", { value: percent(to) }) };
    }
    if (to === undefined) {
      return { token, label: t("above", { value: percent(from) }) };
    }

    return { token, label: t("between", { from: percent(from), to: percent(to) }) };
  });

  return (
    <section className="aero-block">
      <h2 className="aero-heading">
        {t("title")} {illustration && <IllustrationBadge />}
      </h2>
      <p className="aero-note">{t("unit")}</p>
      <BandScale bands={bands} />
      <p className="aero-note">
        {t("dashes")} {animated && t("slowed", { factor: SLOW_MOTION_FACTOR })} {t("wake")}
      </p>
    </section>
  );
}
