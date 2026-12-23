"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState, type ComponentType } from "react";
import type { DataPanelProps } from "./data-panel";

type Loading = { status: "loading" } | { status: "failed" } | { status: "ready"; Panel: ComponentType<DataPanelProps> };

export function DeferredDataPanel(props: DataPanelProps) {
  const t = useTranslations("Track.data");
  const [loading, setLoading] = useState<Loading>({ status: "loading" });

  useEffect(() => {
    let current = true;
    import("./data-panel").then(
      ({ DataPanel }) => current && setLoading({ status: "ready", Panel: DataPanel }),
      (error: unknown) => {
        console.error(error);
        if (current) {
          setLoading({ status: "failed" });
        }
      },
    );

    return () => {
      current = false;
    };
  }, []);

  if (loading.status === "ready") {
    return <loading.Panel {...props} />;
  }
  if (loading.status === "loading") {
    return <p role="status">{t("loading")}</p>;
  }

  return (
    <div className="track-notice" role="alert">
      <p>{t("failed")}</p>
      <button type="button" className="track-button" onClick={() => window.location.reload()}>
        {t("reload")}
      </button>
    </div>
  );
}
