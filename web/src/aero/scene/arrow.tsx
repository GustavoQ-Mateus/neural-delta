"use client";

import type { RefObject } from "react";
import type { Group } from "three";

export const HEAD_LENGTH = 0.26;

const SHAFT_RADIUS = 0.04;
const HEAD_RADIUS = 0.11;
const DRAWN_ON_TOP = 10;

type ArrowProps = {
  reference: RefObject<Group | null>;
  color: string;
  rotation?: [number, number, number];
};

export function Arrow({ reference, color, rotation }: ArrowProps) {
  return (
    <group ref={reference} rotation={rotation}>
      <mesh renderOrder={DRAWN_ON_TOP}>
        <cylinderGeometry args={[SHAFT_RADIUS, SHAFT_RADIUS, 1, 12]} />
        <meshBasicMaterial color={color} transparent depthTest={false} />
      </mesh>
      <mesh renderOrder={DRAWN_ON_TOP}>
        <coneGeometry args={[HEAD_RADIUS, HEAD_LENGTH, 20]} />
        <meshBasicMaterial color={color} transparent depthTest={false} />
      </mesh>
    </group>
  );
}
