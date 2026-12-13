"use client";

import { useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import { Color, InstancedInterleavedBuffer, InterleavedBufferAttribute, SRGBColorSpace } from "three";
import { LineMaterial } from "three/examples/jsm/lines/LineMaterial.js";
import { LineSegments2 } from "three/examples/jsm/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "three/examples/jsm/lines/LineSegmentsGeometry.js";
import type { Streamline } from "../data/scene-types";
import { bandIndex, VELOCITY_BAND_EDGES } from "../model/color-bands";
import {
  buildStreamlineSegments,
  DASH_LENGTH,
  DASH_PERIOD,
  GAP_LENGTH,
  lineOpacity,
} from "../model/streamline-segments";
import { HIDDEN_BELOW, modeWeight, type BlendRef } from "./blend";

export const SLOW_MOTION_FACTOR = 25;

const LINE_WIDTH_PIXELS = 1.4;

type StreamlinesProps = {
  lines: Streamline[];
  side: 0 | 1;
  blendRef: BlendRef;
  colors: string[];
  speed: number;
  moving: boolean;
};

export function Streamlines({ lines, side, blendRef, colors, speed, moving }: StreamlinesProps) {
  const lineRef = useRef<LineSegments2>(null);
  const segments = useMemo(() => buildStreamlineSegments(lines), [lines]);
  const object = useMemo(() => {
    const geometry = new LineSegmentsGeometry();
    geometry.setPositions(segments.positions);
    const travel = new InstancedInterleavedBuffer(segments.travel, 2, 1);
    geometry.setAttribute("instanceDistanceStart", new InterleavedBufferAttribute(travel, 1, 0));
    geometry.setAttribute("instanceDistanceEnd", new InterleavedBufferAttribute(travel, 1, 1));
    const material = new LineMaterial({
      linewidth: LINE_WIDTH_PIXELS,
      vertexColors: true,
      dashed: true,
      dashSize: DASH_LENGTH,
      gapSize: GAP_LENGTH,
      transparent: true,
      depthWrite: false,
    });

    return new LineSegments2(geometry, material);
  }, [segments]);

  useEffect(() => {
    object.geometry.setColors(bandColorsPerSegment(segments.ratios, colors));
  }, [object, segments, colors]);

  useEffect(
    () => () => {
      object.geometry.dispose();
      object.material.dispose();
    },
    [object],
  );

  useFrame((_, delta) => {
    const line = lineRef.current;
    if (!line) {
      return;
    }

    const weight = modeWeight(blendRef.current, side);
    line.visible = weight > HIDDEN_BELOW;
    line.material.opacity = weight * lineOpacity(lines.length);
    if (moving) {
      const advance = (delta * speed) / SLOW_MOTION_FACTOR;
      line.material.dashOffset = (line.material.dashOffset - advance) % DASH_PERIOD;
    }
  });

  return <primitive ref={lineRef} object={object} />;
}

function bandColorsPerSegment(ratios: Float32Array, colors: string[]): Float32Array {
  const bands = colors.map((color) => new Color().setStyle(color, SRGBColorSpace));
  const values = new Float32Array(ratios.length * 6);
  ratios.forEach((ratio, segment) => {
    const color = bands[bandIndex(ratio, VELOCITY_BAND_EDGES)];
    color.toArray(values, segment * 6);
    color.toArray(values, segment * 6 + 3);
  });

  return values;
}
