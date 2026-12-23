"use client";

import { useTranslations } from "next-intl";
import type { DriverId } from "../data/session-types";

export function DriverName({ id }: { id: DriverId }) {
  const t = useTranslations("Track");

  return (
    <span className="track-driver" data-driver={id}>
      <i aria-hidden="true" />
      {t("driver", { id })}
    </span>
  );
}
