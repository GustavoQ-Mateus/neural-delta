"use client";

import { useThree } from "@react-three/fiber";
import { useEffect, useRef, type RefObject } from "react";
import { PerspectiveCamera } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { centre, framingDistance, type Bounds, type Point } from "../model/camera-framing";

export const FIELD_OF_VIEW = 28;

const AZIMUTH = (34 * Math.PI) / 180;
const ELEVATION = (13 * Math.PI) / 180;
const TOWARD_CAMERA: Point = [
  Math.cos(ELEVATION) * Math.cos(AZIMUTH),
  Math.sin(ELEVATION),
  Math.cos(ELEVATION) * Math.sin(AZIMUTH),
];
const FRAMING_MARGIN = 0.94;
const NEAREST = 3;
const FARTHEST = 60;
const LOWEST_POLAR_ANGLE = Math.PI * 0.52;
const KEY_ROTATE_SPEED = 12;
const KEY_PAN_SPEED = 20;

type OrbitCameraProps = {
  bounds: Bounds;
  keyboardTarget: RefObject<HTMLElement | null>;
  resetRequest: number;
};

export function OrbitCamera({ bounds, keyboardTarget, resetRequest }: OrbitCameraProps) {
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
    handled.current = false;
  }, [resetRequest]);

  useEffect(() => {
    const controls = controlsRef.current;
    if (!controls || handled.current || !(camera instanceof PerspectiveCamera)) {
      return;
    }

    const target = centre(bounds);
    const distance = framingDistance(bounds, TOWARD_CAMERA, camera.fov, aspect) * FRAMING_MARGIN;
    controls.target.set(...target);
    camera.position.set(
      target[0] + TOWARD_CAMERA[0] * distance,
      target[1] + TOWARD_CAMERA[1] * distance,
      target[2] + TOWARD_CAMERA[2] * distance,
    );
    controls.update();
    invalidate();
  }, [camera, bounds, aspect, resetRequest, invalidate]);

  return null;
}

function leaveWheelToThePage(event: WheelEvent): void {
  const page = document.documentElement;
  if (!event.ctrlKey && page.scrollHeight > page.clientHeight) {
    event.stopPropagation();
  }
}
