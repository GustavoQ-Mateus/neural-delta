"use client";

import { useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import { Color, DoubleSide, Mesh, ShaderMaterial, type Group } from "three";
import { LOADED_PRESSURE_ATTRIBUTE } from "../data/load-scene";
import { HIDDEN_BELOW, modeWeight, type BlendRef } from "./blend";

const VERTEX_SHADER = `
attribute float ${LOADED_PRESSURE_ATTRIBUTE};
varying float vPressure;
varying vec3 vNormalView;

void main() {
  vPressure = ${LOADED_PRESSURE_ATTRIBUTE};
  vNormalView = normalMatrix * normal;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const FRAGMENT_SHADER = `
uniform vec3 bandColors[7];
uniform float bandEdges[6];
uniform int firstBand;
uniform int lastBand;
uniform vec3 isolineColor;
uniform float blend;
uniform bool secondMode;
varying float vPressure;
varying vec3 vNormalView;

void main() {
  float dither = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  if ((dither < blend) != secondMode) discard;

  int band = 0;
  float isoline = 0.0;
  float width = max(fwidth(vPressure), 1e-5);
  for (int edge = 0; edge < 6; edge++) {
    if (vPressure >= bandEdges[edge]) band = edge + 1;
    if (edge >= firstBand && edge < lastBand) {
      isoline = max(isoline, 1.0 - smoothstep(0.4, 1.2, abs(vPressure - bandEdges[edge]) / width));
    }
  }
  vec3 color = bandColors[clamp(band, firstBand, lastBand)];
  vec3 normal = normalize(vNormalView) * (gl_FrontFacing ? 1.0 : -1.0);
  float light = 0.62 + 0.38 * max(dot(normal, normalize(vec3(0.25, 0.7, 0.65))), 0.0);
  gl_FragColor = vec4(mix(color * light, isolineColor, isoline * 0.55), 1.0);
  #include <colorspace_fragment>
}
`;

type CarModelProps = {
  car: Group;
  side: 0 | 1;
  blendRef: BlendRef;
  colors: string[];
  edges: number[];
  bands: number[];
  ink: string;
};

export function CarModel({ car, side, blendRef, colors, edges, bands, ink }: CarModelProps) {
  const carRef = useRef<Group>(null);
  const materialRef = useRef<ShaderMaterial>(null);
  const material = useMemo(
    () =>
      new ShaderMaterial({
        vertexShader: VERTEX_SHADER,
        fragmentShader: FRAGMENT_SHADER,
        side: DoubleSide,
        uniforms: {
          bandColors: { value: colors.map((color) => new Color(color)) },
          bandEdges: { value: edges },
          firstBand: { value: bands[0] },
          lastBand: { value: bands[bands.length - 1] },
          isolineColor: { value: new Color(ink) },
          blend: { value: 0 },
          secondMode: { value: side === 1 },
        },
      }),
    [colors, edges, bands, ink, side],
  );

  useEffect(() => {
    materialRef.current = material;
    car.traverse((object) => {
      if (object instanceof Mesh) {
        object.material = material;
      }
    });

    return () => material.dispose();
  }, [car, material]);

  useFrame(() => {
    if (materialRef.current && carRef.current) {
      materialRef.current.uniforms.blend.value = blendRef.current;
      carRef.current.visible = modeWeight(blendRef.current, side) > HIDDEN_BELOW;
    }
  });

  return <primitive ref={carRef} object={car} />;
}
