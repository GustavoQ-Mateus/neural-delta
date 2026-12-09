"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useId, useMemo, useRef, useState } from "react";
import type { LoadedScene } from "../data/load-scene";
import type { Mode, SceneMode } from "../data/scene-types";
import type { Forces } from "../model/force-curve";
import { AeroCanvas } from "../scene/aero-canvas";
import { LABELS, type LabelElements, type LabelName } from "../scene/label-projector";
import { readScenePalette } from "../scene/scene-palette";
import { IllustrationBadge } from "./illustration-badge";
import { LoadError } from "./load-error";
import { useMediaQuery } from "./use-media-query";

type SceneStageProps = {
  data: LoadedScene;
  mode: Mode;
  speedKmh: number;
  forces: Forces;
  moving: boolean;
  reducedMotion: boolean;
};

export function SceneStage({ data, mode, speedKmh, forces, moving, reducedMotion }: SceneStageProps) {
  const t = useTranslations("Aero");
  const format = useFormatter();
  const helpId = useId();
  const view = useRef<HTMLDivElement>(null);
  const labels = useRef<LabelElements>({
    downforce: { box: null, leader: null },
    drag: { box: null, leader: null },
    wake: { box: null, leader: null },
  });
  const [resetRequest, setResetRequest] = useState(0);
  const [drawable] = useState(() => document.createElement("canvas").getContext("webgl2") !== null);
  const scheme = useMediaQuery("(prefers-color-scheme: dark)") ? "dark" : "light";
  const palette = useMemo(() => readScenePalette(scheme), [scheme]);
  const current = data.scene.modes[mode];
  const illustrations = illustratedElements(current).map((element) => t(`illustration.${element}`));
  const newtons = (force: number) => t("forces.newtons", { value: format.number(force, { maximumFractionDigits: 0 }) });
  const captions: Record<LabelName, { name: string; value?: string }> = {
    downforce: { name: t("forces.downforce"), value: newtons(forces.downforce) },
    drag: { name: t("forces.drag"), value: newtons(forces.drag) },
    wake: { name: t("scene.wake") },
  };

  if (!drawable) {
    return (
      <div className="aero-stage">
        <LoadError problem="webgl" />
      </div>
    );
  }

  return (
    <div className="aero-stage">
      <div
        ref={view}
        className="aero-view"
        role="group"
        tabIndex={0}
        aria-label={t("scene.label")}
        aria-describedby={helpId}
      >
        <AeroCanvas
          data={data}
          mode={mode}
          speedKmh={speedKmh}
          moving={moving}
          reducedMotion={reducedMotion}
          palette={palette}
          labels={labels}
          keyboardTarget={view}
          resetRequest={resetRequest}
        />
        <svg className="aero-leaders" aria-hidden="true">
          {LABELS.map((name) => (
            <line
              key={name}
              ref={(node) => {
                labels.current[name].leader = node;
              }}
            />
          ))}
        </svg>
        {LABELS.map((name) => (
          <p
            key={name}
            className="aero-label"
            aria-hidden="true"
            ref={(node) => {
              labels.current[name].box = node;
            }}
          >
            <span>{captions[name].name}</span>
            {captions[name].value && <strong>{captions[name].value}</strong>}
            {name === "wake" && current.wake.origin === "illustration" && <IllustrationBadge />}
          </p>
        ))}
      </div>
      <div className="aero-stage-foot">
        <div>
          {illustrations.length > 0 && (
            <p className="aero-notice">{t("illustration.notice", { elements: format.list(illustrations) })}</p>
          )}
          <p id={helpId} className="aero-help">
            <span className="aero-help-pointer">{t("scene.pointerHelp")}</span>
            <span className="aero-help-stacked">{t("scene.stackedHelp")}</span>
            <span className="aero-help-touch">{t("scene.touchHelp")}</span>{" "}
            <span className="aero-help-keys">{t("scene.keyboardHelp")}</span>
          </p>
        </div>
        <button type="button" className="aero-button" onClick={() => setResetRequest((count) => count + 1)}>
          {t("scene.recentre")}
        </button>
      </div>
    </div>
  );
}

function illustratedElements(mode: SceneMode) {
  const origins = [
    ["streamlines", mode.streamlines.origin],
    ["pressure", mode.pressure_map.origin],
    ["wake", mode.wake.origin],
  ] as const;

  return origins.filter(([, origin]) => origin === "illustration").map(([element]) => element);
}
