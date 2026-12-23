"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState, type ReactNode } from "react";
import type { TrackData } from "../data/load-track-data";
import { formatDate } from "../model/formats";
import type { MapLayers } from "../model/map-scene";
import { sessionBestSectors } from "../model/sector-split";
import { DeferredDataPanel } from "./deferred-data-panel";
import { LapClock } from "./lap-clock";
import { LapFooter } from "./lap-footer";
import { LapNotes } from "./lap-notes";
import { TimesPanel } from "./times-panel";
import { TrackHeader } from "./track-header";
import { TrackPanel } from "./track-panel";
import { useLapModel } from "./use-lap-model";
import { useMediaQuery } from "./use-media-query";
import { ViewMenu } from "./view-menu";
import type { ViewKey } from "./views";

const INITIAL_LAYERS: MapLayers = { sectors: true, aero: true, overtake: true, calculated: false };
const INITIAL_RIVAL = 1;
const PHONE_QUERY = "(max-width: 47.5rem)";

export function LapScreen({ data, links }: { data: TrackData; links: ReactNode }) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const model = useLapModel(data);
  const [rival, setRival] = useState(INITIAL_RIVAL);
  const [layers, setLayers] = useState(INITIAL_LAYERS);
  const phone = useMediaQuery(PHONE_QUERY);
  const [view, setView] = useState<ViewKey>("track");
  const { trackLap, session } = data;
  const { lap, track } = trackLap;
  const { race } = model;
  const best = race && sessionBestSectors(model.sectorTimes, race.session.session);
  const identity = t("identity", {
    session: t(`session.${lap.session}`),
    date: formatDate(lap.date, locale),
    compound: t(`compound.${lap.compound}`),
  });

  const problem = session.status === "ready" ? "invalid" : session.status;
  const menu = <ViewMenu key="menu" view={view} onView={setView} />;
  const panel = (
    <section key="view" className="track-view" data-view={view} aria-label={t(`views.${view}`)}>
      {view === "track" && (
        <TrackPanel
          track={track}
          model={model}
          best={best}
          problem={problem}
          layers={layers}
          onLayers={setLayers}
          rival={rival}
          onRival={setRival}
        />
      )}
      {view === "times" && <TimesPanel model={model} problem={problem} rival={rival} onRival={setRival} />}
      {view === "data" && <DeferredDataPanel model={model} rival={rival} />}
    </section>
  );
  const footer = <LapFooter key="footer" model={model} rival={rival} phone={phone} />;
  const notes = <LapNotes key="notes" model={model} credits={trackLap.credits} />;

  return (
    <>
      <TrackHeader
        title={t("heading", { track: t(`track.${track.id}`), season: String(lap.season) })}
        detail={identity}
        links={links}
      >
        <LapClock model={model} />
      </TrackHeader>
      <div className="track-screen">{phone ? [footer, panel, notes, menu] : [menu, panel, footer, notes]}</div>
    </>
  );
}
