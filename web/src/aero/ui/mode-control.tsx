"use client";

import { useTranslations } from "next-intl";
import { MODES, type Mode } from "../data/scene-types";

type ModeControlProps = {
  mode: Mode;
  onChange: (mode: Mode) => void;
};

export function ModeControl({ mode, onChange }: ModeControlProps) {
  const t = useTranslations("Aero.mode");

  return (
    <fieldset className="aero-block">
      <legend className="aero-heading">{t("legend")}</legend>
      <div className="aero-segments">
        {MODES.map((option) => (
          <label key={option} className="aero-segment">
            <input
              type="radio"
              name="aero-mode"
              value={option}
              checked={mode === option}
              onChange={() => onChange(option)}
            />
            <span>{t(option)}</span>
          </label>
        ))}
      </div>
      <p className="aero-note">{t(`detail.${mode}`)}</p>
    </fieldset>
  );
}
