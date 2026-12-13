"use client";

import { useThree } from "@react-three/fiber";
import { useEffect, useRef, type RefObject } from "react";
import { PerspectiveCamera } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { describeView, frameScene, type Point } from "../model/camera-framing";

export const FIELD_OF_VIEW = 28;

const NEAREST = 3;
const FARTHEST = 60;
const LOWEST_POLAR_ANGLE = Math.PI * 0.52;
const KEY_ROTATE_SPEED = 12;
const KEY_PAN_SPEED = 20;

type OrbitCameraProps = {
  points: Point[];
  keyboardTarget: RefObject<HTMLElement | null>;
  resetRequest: number;
};

export function OrbitCamera({ points, keyboardTarget, resetRequest }: OrbitCameraProps) {
  const camera = useThree((state) => state.camera);
  const canvas = useThree((state) => state.gl.domElement);
  const invalidate = useThree((state) => state.invalidate);
  const aspect = useThree((state) => state.size.width / state.size.height);
  const controlsRef = useRef<OrbitControls>(null);
  const handled = useRef(false);

  useEffect(() => {
    const created = new OrbitControls(camera, canvas);
    created.minDistance = NEAREST;
    created.maxDistance = FARTHEST;
    created.maxPolarAngle = LOWEST_POLAR_ANGLE;
    created.keyRotateSpeed = KEY_ROTATE_SPEED;
    created.keyPanSpeed = KEY_PAN_SPEED;
    const changed = () => invalidate();
    const started = () => {
      handled.current = true;
    };
    created.addEventListener("change", changed);
    created.addEventListener("start", started);
    const keys = keyboardTarget.current;
    if (keys) {
      created.listenToKeyEvents(keys);
      keys.addEventListener("keydown", started);
      keys.addEventListener("wheel", leaveWheelToThePage, { capture: true, passive: true });
    }
    controlsRef.current = created;

    return () => {
      keys?.removeEventListener("keydown", started);
      keys?.removeEventListener("wheel", leaveWheelToThePage, { capture: true });
      created.dispose();
      controlsRef.current = null;
    };
  }, [camera, canvas, invalidate, keyboardTarget]);

  useEffect(() => {
    if (process.env.NODE_ENV === "production") {
      return;
    }

    const printView = (event: KeyboardEvent) => {
      const controls = controlsRef.current;
      if (event.code !== "KeyC" || event.ctrlKey || event.metaKey || !controls) {
        return;
      }

      console.log(describeView(camera.position.clone().sub(controls.target).toArray(), aspect));
    };
    window.addEventListener("keydown", printView);

    return () => window.removeEventListener("keydown", printView);
  }, [camera, aspect]);

  useEffect(() => {
    handled.current = false;
  }, [resetRequest]);

  useEffect(() => {
    const controls = controlsRef.current;
    if (!controls || handled.current || !(camera instanceof PerspectiveCamera)) {
      return;
    }

    const { target, distance, towardCamera } = frameScene(points, camera.fov, aspect);
    controls.target.set(...target);
    camera.position.set(
      target[0] + towardCamera[0] * distance,
      target[1] + towardCamera[1] * distance,
      target[2] + towardCamera[2] * distance,
    );
    controls.update();
    invalidate();
  }, [camera, points, aspect, resetRequest, invalidate]);

  return null;
}

function leaveWheelToThePage(event: WheelEvent): void {
  const page = document.documentElement;
  if (!event.ctrlKey && page.scrollHeight > page.clientHeight) {
    event.stopPropagation();
  }
}
