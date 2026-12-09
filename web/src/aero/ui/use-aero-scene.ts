"use client";

import { useCallback, useEffect, useState } from "react";
import { loadScene, SCENE_PATH, SceneLoadError, type LoadedScene, type SceneProblem } from "../data/load-scene";

export type SceneState =
  { status: "loading" } | { status: "error"; problem: SceneProblem } | { status: "ready"; data: LoadedScene };

export function useAeroScene(): { state: SceneState; retry: () => void } {
  const [state, setState] = useState<SceneState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    loadScene(new URL(SCENE_PATH, document.baseURI), fetch, abort.signal).then(
      (data) => {
        if (!abort.signal.aborted) {
          setState({ status: "ready", data });
        }
      },
      (error: unknown) => {
        if (abort.signal.aborted) {
          return;
        }
        console.error(error);
        setState({ status: "error", problem: error instanceof SceneLoadError ? error.problem : "unreachable" });
      },
    );

    return () => abort.abort();
  }, [attempt]);

  const retry = useCallback(() => {
    setState({ status: "loading" });
    setAttempt((previous) => previous + 1);
  }, []);

  return { state, retry };
}
