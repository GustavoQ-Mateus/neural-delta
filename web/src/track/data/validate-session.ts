import Ajv2020 from "ajv/dist/2020";
import type { TrackLap } from "./lap-types";
import schema from "./session-laps.schema.json";
import { DRIVER_IDS, type Driver, type SessionLaps } from "./session-types";

const MILLISECONDS = 1000;
const MAXIMUM_STEP = 10;
const STEP_TOLERANCE = 0.01;

const ajv = new Ajv2020({ formats: { "date-time": true, date: true, uri: true } });
const matchesContract = ajv.compile<SessionLaps>(schema);

export type SessionValidation =
  { status: "valid"; session: SessionLaps } | { status: "invalid"; problems: string[] } | { status: "foreign" };

export function validateSession(value: unknown, trackLap: TrackLap): SessionValidation {
  if (!matchesContract(value)) {
    const problems = (matchesContract.errors ?? []).map((error) => `${error.instancePath || "/"} ${error.message}`);

    return { status: "invalid", problems };
  }
  if (value.provenance.data_manifest_sha256 !== trackLap.provenance.data_manifest_sha256) {
    return { status: "foreign" };
  }

  const problems = inconsistencies(value, trackLap);

  return problems.length === 0 ? { status: "valid", session: value } : { status: "invalid", problems };
}

function inconsistencies({ session, drivers }: SessionLaps, { lap, track }: TrackLap): string[] {
  const [first] = drivers;
  const distances = first.lap.samples.map((sample) => sample.distance);
  const sectorsMatch = first.lap.sector_times.every((time, index) => millis(time) === millis(lap.sector_times[index]));
  const checks: [boolean, string][] = [
    [drivers.every(({ id }, index) => id === DRIVER_IDS[index]), "drivers must be identified from A in order"],
    [sortedByLapTime(drivers), "drivers must be sorted by lap time"],
    [millis(first.lap.lap_time) === millis(lap.lap_time), "the first lap time differs from lap.json"],
    [sectorsMatch, "the first sector times differ from lap.json"],
    [first.lap.compound === lap.compound, "the first compound differs from lap.json"],
    [
      session.season === lap.season && session.date === lap.date && session.id === lap.session,
      "the session differs from lap.json",
    ],
    [drivers.every((driver) => sameDistances(driver, distances)), "every driver needs the same sample distances"],
    [constantStep(distances), `sample distances need a constant step of at most ${MAXIMUM_STEP} m`],
    [distances.every((distance) => distance < track.length), "sample distances must stay below the track length"],
    [drivers.every(timesIncrease), "sample times must increase and stay below the lap time"],
    [
      drivers.every(({ stints }) => stints.every((stint) => stint.first_lap <= stint.last_lap)),
      "a stint cannot end before it starts",
    ],
    [bestSectorsCover(session.best_sector_times, drivers), "a best sector time is slower than an exported one"],
  ];

  return checks.filter(([holds]) => !holds).map(([, problem]) => problem);
}

function sortedByLapTime(drivers: Driver[]): boolean {
  return drivers.every(({ lap }, index) => index === 0 || lap.lap_time >= drivers[index - 1].lap.lap_time);
}

function sameDistances({ lap }: Driver, distances: number[]): boolean {
  return (
    lap.samples.length === distances.length &&
    lap.samples.every((sample, index) => sample.distance === distances[index])
  );
}

function constantStep(distances: number[]): boolean {
  const step = distances[1] - distances[0];

  return (
    step > 0 &&
    step <= MAXIMUM_STEP + STEP_TOLERANCE &&
    distances.every(
      (distance, index) => index === 0 || Math.abs(distance - distances[index - 1] - step) <= STEP_TOLERANCE,
    )
  );
}

function timesIncrease({ lap }: Driver): boolean {
  return lap.samples.every(
    ({ time }, index) => time < lap.lap_time && (index === 0 || time > lap.samples[index - 1].time),
  );
}

function bestSectorsCover(best: number[], drivers: Driver[]): boolean {
  return best.every((time, sector) => drivers.every(({ lap }) => millis(time) <= millis(lap.sector_times[sector])));
}

function millis(seconds: number): number {
  return Math.round(seconds * MILLISECONDS);
}
