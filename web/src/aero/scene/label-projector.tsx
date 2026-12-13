"use client";

import { useFrame } from "@react-three/fiber";
import type { RefObject } from "react";
import { Vector3 } from "three";
import { separateLabels } from "../model/arrow-layout";

export const LABELS = ["downforce", "drag", "wake"] as const;

export type LabelName = (typeof LABELS)[number];
export type SceneAnchors = Record<LabelName, Vector3>;
export type LabelElements = Record<LabelName, { box: HTMLElement | null; leader: SVGLineElement | null }>;

type LabelProjectorProps = {
  anchors: RefObject<SceneAnchors>;
  elements: RefObject<LabelElements>;
};

export function LabelProjector({ anchors, elements }: LabelProjectorProps) {
  useFrame(({ camera, size }) => {
    camera.updateMatrixWorld();
    const placed = LABELS.flatMap((name) => {
      const { box, leader } = elements.current[name];
      if (!box || !leader) {
        return [];
      }

      const point = new Vector3().copy(anchors.current[name]).project(camera);
      const x = ((point.x + 1) / 2) * size.width;
      const y = ((1 - point.y) / 2) * size.height;
      const behind = point.z > 1;

      return [{ box, leader, behind, x, y, width: box.offsetWidth, height: box.offsetHeight }];
    });

    separateLabels(placed, size).forEach(({ left, top }, index) => {
      const { box, leader, behind, x, y, height } = placed[index];
      const visibility = behind ? "hidden" : "visible";
      box.style.transform = `translate3d(${Math.round(left)}px, ${Math.round(top)}px, 0)`;
      box.style.visibility = visibility;
      leader.style.visibility = visibility;
      leader.setAttribute("x1", String(x));
      leader.setAttribute("y1", String(y));
      leader.setAttribute("x2", String(left));
      leader.setAttribute("y2", String(top + height));
    });
  });

  return null;
}
