"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState, type ReactNode } from "react";
import type { TrackData } from "../data/load-track-data";
import { formatDate } from "../model/formats";
import type { MapLayers } from "../model/map-scene";
import { sessionBestSectors } from "../model/sector-split";
import { CarStrip } from "./car-strip";
import { LapClock } from "./lap-clock";
import { LapNotes } from "./lap-notes";
import { LayerSwitches } from "./layer-switches";
import { LivePanel } from "./live-panel";
import { PlayButton } from "./play-button";
import { PointSlider } from "./point-slider";
import { SessionNotice } from "./session-notice";
import { TimingTable } from "./timing-table";
import { TrackHeader } from "./track-header";
import { TrackMap } from "./track-map";
import { useLapModel } from "./use-lap-model";
import { ViewMenu } from "./view-menu";
import { WeatherList } from "./weather-list";

const INITIAL_LAYERS: MapLayers = { sectors: true, aero: true, overtake: true, calculated: false };
const INITIAL_RIVAL = 1;

export function LapScreen({ data, links }: { data: TrackData; links: ReactNode }) {
  const t = useTranslations("Track");
  const locale = useLocale();
  const model = useLapModel(data);
  const [rival, setRival] = useState(INITIAL_RIVAL);
  const [layers, setLayers] = useState(INITIAL_LAYERS);
  const { trackLap, session } = data;
  const { lap, track } = trackLap;
  const { race } = model;
  const best = race && sessionBestSectors(model.sectorTimes, race.session.session);
  const identity = t("identity", {
    session: t(`session.${lap.session}`),
    date: formatDate(lap.date, locale),
    compound: t(`compound.${lap.compound}`),
  });

  return (
    <>
      <TrackHeader
        title={t("heading", { track: t(`track.${track.id}`), season: String(lap.season) })}
        detail={identity}
        links={links}
      >
        <LapClock model={model} />
      </TrackHeader>
      <div className="track-screen">
        <ViewMenu />
        <section className="track-view" aria-label={t("views.track")}>
          <TrackMap track={track} model={model} layers={layers} best={best} rival={rival} />
          <LivePanel model={model} best={best} rival={rival} />
          <div className="track-side">
            {race ? (
              <TimingTable session={race.session} rival={rival} onRival={setRival} />
            ) : (
              <SessionNotice problem={session.status === "ready" ? "invalid" : session.status} />
            )}
            <LayerSwitches layers={layers} onChange={setLayers} />
          </div>
        </section>
        <footer className="track-footer">
          {race && <PlayButton playback={race.playback} />}
          <div className="track-timeline">
            {race && <CarStrip race={race} rival={rival} />}
            <PointSlider model={model} />
          </div>
          {race && <WeatherList weather={race.session.session.weather} />}
        </footer>
        <LapNotes model={model} credits={trackLap.credits} />
      </div>
    </>
  );
}
