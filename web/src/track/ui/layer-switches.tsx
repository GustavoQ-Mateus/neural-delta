"use client";

import * as Switch from "@radix-ui/react-switch";
import { Route, Timer, Wind, Zap } from "lucide-react";
import { useTranslations } from "next-intl";
import { useId } from "react";
import type { MapLayers } from "../model/map-scene";

const LAYERS = [
  { key: "sectors", Icon: Timer },
  { key: "aero", Icon: Wind },
  { key: "overtake", Icon: Zap },
  { key: "calculated", Icon: Route },
] as const;

type LayerSwitchesProps = {
  layers: MapLayers;
  onChange: (layers: MapLayers) => void;
};

export function LayerSwitches({ layers, onChange }: LayerSwitchesProps) {
  const t = useTranslations("Track.layers");
  const id = useId();

  return (
    <fieldset className="track-layers">
      <legend className="track-sr">{t("label")}</legend>
      {LAYERS.map(({ key, Icon }) => (
        <label key={key} className="track-layer" data-layer={key} htmlFor={`${id}-${key}`}>
          <Icon aria-hidden="true" />
          {t(key)}
          <Switch.Root
            id={`${id}-${key}`}
            className="track-switch"
            checked={layers[key]}
            onCheckedChange={(checked) => onChange({ ...layers, [key]: checked })}
          >
            <Switch.Thumb className="track-switch-thumb" />
          </Switch.Root>
        </label>
      ))}
    </fieldset>
  );
}
