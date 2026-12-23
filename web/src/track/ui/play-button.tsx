"use client";

import { Pause, Play, RotateCcw } from "lucide-react";
import { useTranslations } from "next-intl";
import type { Playback } from "../model/playback";
import { useStoreValue } from "./use-store-value";

const ACTIONS = {
  idle: { label: "play", Icon: Play },
  playing: { label: "pause", Icon: Pause },
  ended: { label: "again", Icon: RotateCcw },
} as const;

export function PlayButton({ playback }: { playback: Playback }) {
  const t = useTranslations("Track.playback");
  const status = useStoreValue(playback.subscribe, playback.status);
  const { label, Icon } = ACTIONS[status];

  return (
    <button type="button" className="track-play" onClick={status === "playing" ? playback.pause : playback.play}>
      <Icon aria-hidden="true" />
      {t(label)}
    </button>
  );
}
