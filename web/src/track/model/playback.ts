const MILLISECONDS_PER_SECOND = 1000;

export type Scheduler = {
  now: () => number;
  request: (callback: () => void) => number;
  cancel: (handle: number) => void;
};
export type Cursor = {
  get: () => number;
  seek: (value: number) => void;
  subscribe: (listener: () => void) => () => void;
};
export type PlaybackStatus = "idle" | "playing" | "ended";
export type Playback = Cursor & { status: () => PlaybackStatus; play: () => void; pause: () => void };

export function createCursor(): Cursor {
  const { notify, subscribe } = createSubscription();
  let value = 0;

  return {
    get: () => value,
    seek: (next) => {
      value = next;
      notify();
    },
    subscribe,
  };
}

export function createPlayback(end: number, scheduler: Scheduler): Playback {
  const { notify, subscribe } = createSubscription();
  let time = 0;
  let frame: number | null = null;
  let anchor = { time: 0, at: 0 };

  const elapsed = () => Math.min(end, anchor.time + (scheduler.now() - anchor.at) / MILLISECONDS_PER_SECOND);
  const halt = () => {
    if (frame !== null) {
      scheduler.cancel(frame);
      frame = null;
    }
  };
  const tick = () => {
    time = elapsed();
    frame = time < end ? scheduler.request(tick) : null;
    notify();
  };

  return {
    get: () => time,
    status: () => {
      if (frame !== null) {
        return "playing";
      }

      return time >= end ? "ended" : "idle";
    },
    play: () => {
      if (frame !== null) {
        return;
      }
      time = time < end ? time : 0;
      anchor = { time, at: scheduler.now() };
      frame = scheduler.request(tick);
      notify();
    },
    pause: () => {
      if (frame === null) {
        return;
      }
      time = elapsed();
      halt();
      notify();
    },
    seek: (next) => {
      halt();
      time = Math.min(end, Math.max(0, next));
      notify();
    },
    subscribe,
  };
}

function createSubscription() {
  const listeners = new Set<() => void>();

  return {
    notify: () => listeners.forEach((listener) => listener()),
    subscribe: (listener: () => void) => {
      listeners.add(listener);

      return () => void listeners.delete(listener);
    },
  };
}
