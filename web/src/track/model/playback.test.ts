import { describe, expect, it } from "vitest";
import { createCursor, createPlayback, type Scheduler } from "./playback";

const END = 10;

function fakeScheduler() {
  let clock = 0;
  let pending = new Map<number, () => void>();
  let handle = 0;
  const scheduler: Scheduler = {
    now: () => clock,
    request: (callback) => {
      pending.set((handle += 1), callback);

      return handle;
    },
    cancel: (cancelled) => void pending.delete(cancelled),
  };
  const advance = (milliseconds: number) => {
    clock += milliseconds;
    const due = pending;
    pending = new Map();
    due.forEach((callback) => callback());
  };

  return { scheduler, advance, frames: () => pending.size };
}

describe("playback", () => {
  it("stays still until asked to play", () => {
    const { scheduler, advance, frames } = fakeScheduler();
    const playback = createPlayback(END, scheduler);

    advance(5000);

    expect([playback.status(), playback.get(), frames()]).toEqual(["idle", 0, 0]);
  });

  it("follows the elapsed time however irregular the frames are", () => {
    const { scheduler, advance } = fakeScheduler();
    const playback = createPlayback(END, scheduler);

    playback.play();
    [16, 17, 900, 3, 2064].forEach(advance);

    expect(playback.get()).toBeCloseTo(3, 9);
  });

  it("keeps the time while paused and continues from there", () => {
    const { scheduler, advance, frames } = fakeScheduler();
    const playback = createPlayback(END, scheduler);

    playback.play();
    advance(2000);
    playback.pause();
    advance(5000);

    expect([playback.status(), playback.get(), frames()]).toEqual(["idle", 2, 0]);

    playback.play();
    advance(1000);

    expect(playback.get()).toBeCloseTo(3, 9);
  });

  it("ends exactly at the end and plays again from the start", () => {
    const { scheduler, advance, frames } = fakeScheduler();
    const playback = createPlayback(END, scheduler);

    playback.play();
    advance(12_000);

    expect([playback.status(), playback.get(), frames()]).toEqual(["ended", END, 0]);

    playback.play();

    expect([playback.status(), playback.get()]).toEqual(["playing", 0]);
  });

  it("pauses when a point is chosen and keeps it inside the lap", () => {
    const { scheduler, advance } = fakeScheduler();
    const playback = createPlayback(END, scheduler);

    playback.play();
    playback.seek(4);
    advance(3000);

    expect([playback.status(), playback.get()]).toEqual(["idle", 4]);

    playback.seek(99);

    expect(playback.get()).toBe(END);
  });

  it("tells subscribers about every change until they leave", () => {
    const { scheduler } = fakeScheduler();
    const playback = createPlayback(END, scheduler);
    const seen: number[] = [];
    const leave = playback.subscribe(() => seen.push(playback.get()));

    playback.seek(1);
    leave();
    playback.seek(2);

    expect(seen).toEqual([1]);
  });
});

describe("cursor", () => {
  it("stores the chosen value and tells subscribers", () => {
    const cursor = createCursor();
    const seen: number[] = [];
    cursor.subscribe(() => seen.push(cursor.get()));

    cursor.seek(250);

    expect([cursor.get(), seen]).toEqual([250, [250]]);
  });
});
