"use client";

import type { LapModel } from "../model/lap-model";
import { CarStrip } from "./car-strip";
import { PlayButton } from "./play-button";
import { PointSlider } from "./point-slider";
import { WeatherList } from "./weather-list";

type LapFooterProps = {
  model: LapModel;
  rival: number;
  phone: boolean;
};

export function LapFooter({ model, rival, phone }: LapFooterProps) {
  const { race } = model;
  const play = race && <PlayButton key="play" playback={race.playback} />;
  const timeline = (
    <div key="timeline" className="track-timeline">
      {race && <CarStrip race={race} rival={rival} />}
      <PointSlider model={model} />
    </div>
  );

  return (
    <footer className="track-footer">
      {phone ? [timeline, play] : [play, timeline]}
      {race && <WeatherList weather={race.session.session.weather} />}
    </footer>
  );
}
