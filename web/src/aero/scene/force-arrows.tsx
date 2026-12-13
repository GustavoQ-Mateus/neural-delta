"use client";

import { useFrame } from "@react-three/fiber";
import { useRef, type RefObject } from "react";
import { Group, Mesh, Vector3 } from "three";
import type { Bounds } from "../model/camera-framing";
import { ARROW_CLEARANCE, arrowLength } from "../model/arrow-layout";
import type { Forces } from "../model/force-curve";
import { Arrow, HEAD_LENGTH } from "./arrow";
import type { BlendRef } from "./blend";
import type { SceneAnchors } from "./label-projector";

const SHORTEST_VISIBLE = 0.005;
const LARGEST_HEAD_SHARE = 0.55;

type ForceArrowsProps = {
  car: Bounds;
  corner: Forces;
  straight: Forces;
  largest: number;
  blendRef: BlendRef;
  ink: string;
  anchors: RefObject<SceneAnchors>;
};

export function ForceArrows({ car, corner, straight, largest, blendRef, ink, anchors }: ForceArrowsProps) {
  const downforce = useRef<Group>(null);
  const drag = useRef<Group>(null);

  useFrame(() => {
    const mix = (from: number, to: number) => from + (to - from) * blendRef.current;
    const middle = (car.minimum[0] + car.maximum[0]) / 2;

    const load = mix(corner.downforce, straight.downforce);
    const loadLength = arrowLength(load, largest);
    const roof = new Vector3(middle, car.maximum[1] + ARROW_CLEARANCE, (car.minimum[2] + car.maximum[2]) / 2);
    const above = roof.clone().setY(roof.y + loadLength);
    shape(downforce.current, load < 0 ? roof : above, loadLength);
    downforce.current?.rotation.set(load < 0 ? 0 : Math.PI, 0, 0);
    anchors.current.downforce.copy(above);

    const resistance = arrowLength(mix(corner.drag, straight.drag), largest);
    const tail = new Vector3(middle, car.maximum[1] + ARROW_CLEARANCE, car.minimum[2]);
    shape(drag.current, tail, resistance);
    anchors.current.drag.copy(tail).setZ(tail.z - resistance);
  });

  return (
    <>
      <Arrow reference={downforce} color={ink} />
      <Arrow reference={drag} color={ink} rotation={[-Math.PI / 2, 0, 0]} />
    </>
  );
}

function shape(arrow: Group | null, origin: Vector3, length: number): void {
  if (!arrow) {
    return;
  }

  const [shaft, head] = arrow.children as Mesh[];
  const headLength = Math.min(HEAD_LENGTH, length * LARGEST_HEAD_SHARE);
  const shaftLength = length - headLength;
  arrow.visible = length > SHORTEST_VISIBLE;
  arrow.position.copy(origin);
  shaft.scale.y = Math.max(shaftLength, SHORTEST_VISIBLE);
  shaft.position.y = shaftLength / 2;
  head.scale.setScalar(headLength / HEAD_LENGTH);
  head.position.y = shaftLength + headLength / 2;
}
