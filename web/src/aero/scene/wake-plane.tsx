"use client";

import { useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import { Color, DataTexture, DoubleSide, LinearFilter, Mesh, PlaneGeometry, RedFormat, ShaderMaterial } from "three";
import type { Wake } from "../data/scene-types";
import { VELOCITY_BAND_EDGES } from "../model/color-bands";
import { HIDDEN_BELOW, modeWeight, type BlendRef } from "./blend";

const LARGEST_RATIO = 2;
const BYTE = 255;

const VERTEX_SHADER = `
uniform vec2 grid;
varying vec2 vGrid;
varying vec2 vPlane;

void main() {
  vPlane = uv;
  vGrid = (uv * (grid - 1.0) + 0.5) / grid;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const FRAGMENT_SHADER = `
uniform sampler2D speedRatios;
uniform vec3 bandColors[${VELOCITY_BAND_EDGES.length + 1}];
uniform float bandEdges[${VELOCITY_BAND_EDGES.length}];
uniform vec3 outlineColor;
uniform float weight;
varying vec2 vGrid;
varying vec2 vPlane;

void main() {
  float ratio = texture2D(speedRatios, vGrid).r * ${LARGEST_RATIO.toFixed(1)};
  float width = max(fwidth(ratio), 1e-5);
  vec3 color = bandColors[0];
  float isoline = 0.0;
  for (int band = 0; band < ${VELOCITY_BAND_EDGES.length}; band++) {
    if (ratio >= bandEdges[band]) color = bandColors[band + 1];
    if (bandEdges[band] < 1.0) {
      isoline = max(isoline, 1.0 - smoothstep(0.5, 1.5, abs(ratio - bandEdges[band]) / width));
    }
  }
  float deficit = 1.0 - smoothstep(0.86, 0.97, ratio);
  vec2 border = min(vPlane, 1.0 - vPlane) / fwidth(vPlane);
  float outline = 1.0 - smoothstep(0.5, 1.5, min(border.x, border.y));
  float alpha = max(max(deficit * 0.55, isoline * 0.9), outline * 0.5);
  gl_FragColor = vec4(mix(color, outlineColor, outline), alpha * weight);
  #include <colorspace_fragment>
}
`;

type WakePlaneProps = {
  wake: Wake;
  side: 0 | 1;
  blendRef: BlendRef;
  colors: string[];
  ink: string;
};

export function WakePlane({ wake, side, blendRef, colors, ink }: WakePlaneProps) {
  const meshRef = useRef<Mesh<PlaneGeometry, ShaderMaterial>>(null);
  const texture = useMemo(() => {
    const bytes = Uint8Array.from(wake.speed_ratio, (ratio) => Math.round(Math.min(ratio / LARGEST_RATIO, 1) * BYTE));
    const data = new DataTexture(bytes, wake.columns, wake.rows, RedFormat);
    data.magFilter = LinearFilter;
    data.minFilter = LinearFilter;
    data.needsUpdate = true;

    return data;
  }, [wake]);
  const material = useMemo(
    () =>
      new ShaderMaterial({
        vertexShader: VERTEX_SHADER,
        fragmentShader: FRAGMENT_SHADER,
        transparent: true,
        depthWrite: false,
        side: DoubleSide,
        uniforms: {
          speedRatios: { value: texture },
          grid: { value: [wake.columns, wake.rows] },
          bandColors: { value: colors.map((color) => new Color(color)) },
          bandEdges: { value: VELOCITY_BAND_EDGES },
          outlineColor: { value: new Color(ink) },
          weight: { value: 0 },
        },
      }),
    [texture, wake, colors, ink],
  );

  useEffect(() => () => texture.dispose(), [texture]);
  useEffect(() => () => material.dispose(), [material]);

  useFrame(() => {
    if (!meshRef.current) {
      return;
    }

    const weight = modeWeight(blendRef.current, side);
    meshRef.current.material.uniforms.weight.value = weight;
    meshRef.current.visible = weight > HIDDEN_BELOW;
  });

  const [left, right] = wake.x_range;
  const [bottom, top] = wake.y_range;

  return (
    <mesh ref={meshRef} position={[(left + right) / 2, (bottom + top) / 2, wake.z]} material={material}>
      <planeGeometry args={[right - left, top - bottom]} />
    </mesh>
  );
}
