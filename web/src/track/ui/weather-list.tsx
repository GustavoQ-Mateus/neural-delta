"use client";

import { useLocale, useTranslations } from "next-intl";
import type { Weather } from "../data/session-types";
import { PERCENT, toCelsius } from "../model/units";

export function WeatherList({ weather }: { weather: Weather }) {
  const t = useTranslations("Track.weather");
  const locale = useLocale();
  const oneDecimal = new Intl.NumberFormat(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const entries = [
    ["air", t("celsius", { value: oneDecimal.format(toCelsius(weather.air_temperature)) })],
    ["humidity", t("percent", { value: Math.round(weather.humidity * PERCENT) })],
    ["track", t("celsius", { value: oneDecimal.format(toCelsius(weather.track_temperature)) })],
    ["wind", t("speed", { value: oneDecimal.format(weather.wind_speed) })],
  ] as const;

  return (
    <dl className="track-weather">
      {entries.map(([key, value]) => (
        <div key={key}>
          <dt>{t(key)}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
