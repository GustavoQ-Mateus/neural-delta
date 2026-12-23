import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import type { Point, TrackLap } from "../data/lap-types";
import { CURVES } from "./interlagos";
import { boundsOf, fitProjection } from "./map-projection";
import { buildMapScene, LABEL_SIZES } from "./map-scene";
import { sectorsOf } from "./sectors";
import { placeAt, wrapDistance } from "./track-path";

const PUBLISHED = fileURLToPath(new URL("../../../public/track/lap.json", import.meta.url));
const OWN_STRETCH = 120;
const PADDING = 44;
const SIZES = [
  { width: 292, height: 440 },
  { width: 392, height: 480 },
  { width: 420, height: 540 },
  { width: 620, height: 560 },
];
const published = existsSync(PUBLISHED);

if (!published) {
  console.warn("web/public/track/lap.json does not exist: the map checks on the real track are skipped.");
}

const apart = ([x, y]: Point, [otherX, otherY]: Point) => Math.hypot(x - otherX, y - otherY);

describe.skipIf(!published).each(SIZES)("map of the exported track at $width px", (size) => {
  const load = () => {
    const { track, lap }: TrackLap = JSON.parse(readFileSync(PUBLISHED, "utf8"));
    const projection = fitProjection(boundsOf([track.centerline]), size, PADDING);
    const layers = { sectors: true, aero: true, overtake: true, calculated: false };

    return { track, projection, scene: buildMapScene(track, sectorsOf(lap, track.length), projection, size, layers) };
  };

  it("keeps every curve number closer to its own curve than to the rest of the track", () => {
    const { track, projection, scene } = load();
    const road = track.centerline.map((point, index) => ({
      at: projection.toScreen(point),
      distance: track.centerline_distance[index],
    }));
    const astray = scene.curves.filter(({ number, at }) => {
      const curve = CURVES[number - 1];
      const own = apart(at, projection.toScreen(placeAt(track, curve).point));

      return road.some(({ at: other, distance }) => {
        const along = wrapDistance(distance - curve, track.length);

        return Math.min(along, track.length - along) > OWN_STRETCH && apart(at, other) < own;
      });
    });

    expect(astray.map(({ number }) => number)).toEqual([]);
  });

  it("keeps every label off the others", () => {
    const { scene } = load();
    const boxes = [
      ...scene.curves.map(({ number, at }) => ({ name: `curve ${number}`, at, ...LABEL_SIZES.curve })),
      ...scene.overtake.map(({ key, label }) => ({ name: key, at: label, ...LABEL_SIZES.overtake })),
      ...scene.sectorTags.map(({ number, at }) => ({ name: `sector ${number}`, at, ...LABEL_SIZES.sector })),
    ];
    const touching = boxes.flatMap((box, index) =>
      boxes
        .slice(index + 1)
        .filter(
          (other) =>
            Math.abs(box.at[0] - other.at[0]) < (box.width + other.width) / 2 &&
            Math.abs(box.at[1] - other.at[1]) < (box.height + other.height) / 2,
        )
        .map((other) => `${box.name} on ${other.name}`),
    );

    expect(touching).toEqual([]);
  });
});
