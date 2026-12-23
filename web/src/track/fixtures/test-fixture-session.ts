import { readFileSync, writeFileSync } from "node:fs";
import { join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import type { Sample, TrackLap } from "../data/lap-types";
import type { Driver, DriverId, SessionLaps, SessionSample, Stint } from "../data/session-types";

type DriverPlan = { id: DriverId; sectorDeltas: number[]; stints: Stint[]; gapAt: number | null };

const MARK = "TEST FIXTURE, synthetic session, not real times, tyres or weather";
const SAMPLE_STEP = 8;
const REFERENCE_STEP = 1;
const SECTORS = 3;
const SHIFT_PER_DRIVER = 9;
const WIGGLE_SECONDS = 0.05;
const WIGGLE_TURNS = 3;
const GAP_LENGTH = 60;
const UNEXPORTED_CAR_MARGIN = 80;
const MILLISECONDS = 1000;
const WEATHER = { air_temperature: 293.15, track_temperature: 305.15, humidity: 0.6, wind_speed: 2.5 };

const stint = (compound: Stint["compound"], first: number, last: number, age = last - first + 1): Stint => ({
  compound,
  first_lap: first,
  last_lap: last,
  tyre_age_at_end: age,
});

const PLANS: DriverPlan[] = [
  { id: "A", sectorDeltas: [0, 0, 0], stints: [stint("HARD", 1, 6), stint("SOFT", 7, 30)], gapAt: null },
  { id: "B", sectorDeltas: [-30, 200, 40], stints: [stint("MEDIUM", 1, 12), stint("SOFT", 13, 27)], gapAt: 0.7 },
  { id: "C", sectorDeltas: [50, 100, 150], stints: [stint("INTERMEDIATE", 1, 4), stint("SOFT", 5, 22)], gapAt: null },
  { id: "D", sectorDeltas: [100, 150, 100], stints: [stint("HARD", 1, 3), stint("MEDIUM", 4, 33, 34)], gapAt: null },
  { id: "E", sectorDeltas: [120, 200, 130], stints: [stint("SOFT", 1, 9), stint("HARD", 10, 24)], gapAt: null },
  { id: "F", sectorDeltas: [-120, 400, 300], stints: [stint("WET", 1, 2), stint("SOFT", 3, 29)], gapAt: null },
  { id: "G", sectorDeltas: [200, 300, 300], stints: [stint("MEDIUM", 1, 15), stint("SOFT", 16, 26)], gapAt: null },
  { id: "H", sectorDeltas: [300, 400, 400], stints: [stint("SOFT", 1, 5), stint("MEDIUM", 6, 19)], gapAt: null },
];

export function buildTestFixtureSession(trackLap: TrackLap, driverCount = PLANS.length): SessionLaps {
  const drivers = PLANS.slice(0, driverCount).map((plan, position) => driver(trackLap, plan, position));
  const fastest = Array.from({ length: SECTORS }, (_, sector) =>
    Math.min(...drivers.map(({ lap }) => millis(lap.sector_times[sector]))),
  );
  fastest[SECTORS - 1] -= UNEXPORTED_CAR_MARGIN;

  return {
    schema_version: "1.0.0",
    provenance: trackLap.provenance,
    credits: [{ name: MARK, url: "https://example.com/test-fixture-session", license: "MIT" }],
    session: {
      season: trackLap.lap.season,
      date: trackLap.lap.date,
      id: trackLap.lap.session,
      best_sector_times: fastest.map((time) => time / MILLISECONDS),
      weather: WEATHER,
    },
    drivers,
  };
}

function driver(trackLap: TrackLap, plan: DriverPlan, position: number): Driver {
  const { lap } = trackLap;
  const sectorTimes = lap.sector_times.map((time, sector) => millis(time) + plan.sectorDeltas[sector]);
  const lapTime = sectorTimes.reduce((total, time) => total + time, 0);

  return {
    id: plan.id,
    lap: {
      number: plan.stints[plan.stints.length - 1].first_lap + 2,
      compound: lap.compound,
      lap_time: lapTime / MILLISECONDS,
      sector_times: sectorTimes.map((time) => time / MILLISECONDS),
      samples: samples(
        trackLap,
        plan,
        position,
        sectorTimes.map((time) => time / MILLISECONDS),
      ),
    },
    stints: plan.stints,
  };
}

function samples(trackLap: TrackLap, plan: DriverPlan, position: number, sectorTimes: number[]): SessionSample[] {
  const { length, centerline_distance: loop } = trackLap.track;
  const { samples: reference } = trackLap.lap;
  const size = Math.floor(loop.length / SECTORS);
  const boundaries = [0, loop[size], loop[2 * size], length];
  const elapsed = referenceClock(reference, length);
  const timeAt = (distance: number) => {
    const sector = boundaries.findLastIndex((from, index) => index < SECTORS && from <= distance);
    const [from, to] = [boundaries[sector], boundaries[sector + 1]];
    const share = (elapsed(distance) - elapsed(from)) / (elapsed(to) - elapsed(from));
    const wiggle =
      WIGGLE_SECONDS * Math.sin(position) * Math.sin((2 * Math.PI * WIGGLE_TURNS * (distance - from)) / (to - from));
    const before = sectorTimes.slice(0, sector).reduce((total, time) => total + time, 0);

    return before + share * sectorTimes[sector] + wiggle;
  };
  const count = Math.ceil(length / SAMPLE_STEP);

  return Array.from({ length: count }, (_, index) => {
    const distance = index * SAMPLE_STEP;
    const channels = sampleAt(reference, distance + position * SHIFT_PER_DRIVER, length);
    const gapStart = plan.gapAt === null ? null : plan.gapAt * length;

    return {
      distance,
      time: round(timeAt(distance)),
      speed: round(channels.speed),
      throttle: channels.throttle,
      brake: channels.brake,
      gear: channels.gear,
      interpolated:
        gapStart === null
          ? position === 0 && channels.interpolated
          : distance >= gapStart && distance < gapStart + GAP_LENGTH,
    };
  });
}

function referenceClock(reference: Sample[], length: number): (distance: number) => number {
  const table = [0];
  for (let distance = REFERENCE_STEP; distance <= length + REFERENCE_STEP; distance += REFERENCE_STEP) {
    table.push(table[table.length - 1] + REFERENCE_STEP / sampleAt(reference, distance, length).speed);
  }

  return (distance) => {
    const index = Math.floor(distance / REFERENCE_STEP);

    return table[index] + (distance / REFERENCE_STEP - index) * (table[index + 1] - table[index]);
  };
}

function sampleAt(reference: Sample[], distance: number, length: number): Sample {
  const wrapped = distance % length;
  const after = reference.findIndex((sample) => sample.distance > wrapped);
  const index = (after === -1 ? reference.length : after) - 1;
  const [from, to] = [reference[index], reference[(index + 1) % reference.length]];
  const span = (after === -1 ? length : to.distance) - from.distance;
  const share = (wrapped - from.distance) / span;

  return { ...from, speed: from.speed + share * (to.speed - from.speed) };
}

function millis(seconds: number): number {
  return Math.round(seconds * MILLISECONDS);
}

function round(value: number): number {
  return Number(value.toFixed(3));
}

function writeTestFixtureSession(directory: string): void {
  const target = resolve(directory);
  const published = fileURLToPath(new URL("../../../public", import.meta.url));
  if (target === published || target.startsWith(published + sep)) {
    throw new Error("Test data never goes into web/public.");
  }

  const trackLap: TrackLap = JSON.parse(readFileSync(join(target, "lap.json"), "utf8"));
  writeFileSync(join(target, "session.json"), JSON.stringify(buildTestFixtureSession(trackLap)));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [directory] = process.argv.slice(2);
  if (!directory) {
    throw new Error("Usage: node src/track/fixtures/test-fixture-session.ts <directory with lap.json>");
  }
  writeTestFixtureSession(directory);
}
