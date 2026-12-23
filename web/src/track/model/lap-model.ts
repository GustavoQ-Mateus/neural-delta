import type { TrackData } from "../data/load-track-data";
import type { Sample } from "../data/lap-types";
import type { SessionLaps } from "../data/session-types";
import { distanceAt, gapAt, timeAt, timingOf, type Timing } from "./lap-timing";
import { createCursor, createPlayback, type Cursor, type Playback, type Scheduler } from "./playback";
import { measuredSectors } from "./sector-split";
import { sectorsOf, type Sector } from "./sectors";

export type Race = {
  session: SessionLaps;
  playback: Playback;
  distanceOf: (driver: number) => number;
  gapAt: (driver: number, distance: number) => number;
};
export type LapModel = {
  length: number;
  samples: Sample[];
  sectors: Sector[];
  sectorTimes: number[];
  lapTime: number;
  cursor: Cursor;
  race: Race | null;
};

export function buildLapModel({ trackLap, session }: TrackData, scheduler: Scheduler): LapModel {
  const { lap, track } = trackLap;
  const { length } = track;
  if (session.status !== "ready") {
    return {
      length,
      samples: lap.samples,
      sectors: sectorsOf(lap, length),
      sectorTimes: lap.sector_times,
      lapTime: lap.lap_time,
      cursor: createCursor(),
      race: null,
    };
  }

  const { drivers } = session.session;
  const [first] = drivers;
  const timings = drivers.map((driver) => timingOf(driver.lap, length));
  const playback = createPlayback(Math.max(...drivers.map((driver) => driver.lap.lap_time)), scheduler);

  return {
    length,
    samples: first.lap.samples,
    sectors: measuredSectors(first.lap, length),
    sectorTimes: first.lap.sector_times,
    lapTime: first.lap.lap_time,
    cursor: distanceCursor(playback, timings[0]),
    race: {
      session: session.session,
      playback,
      distanceOf: (driver) => distanceAt(timings[driver], playback.get()),
      gapAt: (driver, distance) => gapAt(timings[0], timings[driver], distance),
    },
  };
}

function distanceCursor(playback: Playback, timing: Timing): Cursor {
  return {
    get: () => distanceAt(timing, playback.get()),
    seek: (distance) => playback.seek(timeAt(timing, distance)),
    subscribe: playback.subscribe,
  };
}
