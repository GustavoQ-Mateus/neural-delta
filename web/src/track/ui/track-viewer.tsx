"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { LapScreen } from "./lap-screen";
import { LoadFailure } from "./load-failure";
import { LoadingLap } from "./loading-lap";
import { MissingLap } from "./missing-lap";
import { TrackHeader } from "./track-header";
import { useTrackData } from "./use-track-data";
import "@fontsource-variable/saira/wght.css";
import "@fontsource-variable/saira/wght-italic.css";
import "./track.css";

export function TrackViewer({ links }: { links: ReactNode }) {
  const t = useTranslations("Track");
  const { state, retry } = useTrackData();

  if (state.status === "ready") {
    return <LapScreen data={state.data} links={links} />;
  }

  return (
    <>
      <TrackHeader title={t("title")} links={links} />
      {state.status === "loading" && <LoadingLap />}
      {state.status === "failed" && state.problem === "missing" && <MissingLap />}
      {state.status === "failed" && state.problem !== "missing" && (
        <LoadFailure problem={state.problem} onRetry={retry} />
      )}
    </>
  );
}
