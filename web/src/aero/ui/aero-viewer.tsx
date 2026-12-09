"use client";

import { LoadError } from "./load-error";
import { LoadingScene } from "./loading-scene";
import { SceneWorkspace } from "./scene-workspace";
import { useAeroScene } from "./use-aero-scene";
import "./aero.css";

export function AeroViewer() {
  const { state, retry } = useAeroScene();

  if (state.status === "loading") {
    return <LoadingScene />;
  }
  if (state.status === "error") {
    return (
      <div className="aero-failure">
        <LoadError problem={state.problem} onRetry={retry} />
      </div>
    );
  }

  return <SceneWorkspace data={state.data} />;
}
