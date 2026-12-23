const MILLISECONDS_PER_SECOND = 1000;
const MILLISECONDS_PER_MINUTE = 60 * MILLISECONDS_PER_SECOND;
const METERS_PER_KILOMETER = 1000;
const TENTHS_PER_SECOND = 10;
const TENTHS_PER_MINUTE = 60 * TENTHS_PER_SECOND;

export function formatSeconds(seconds: number, locale: string, integerDigits = 1): string {
  return new Intl.NumberFormat(locale, {
    minimumIntegerDigits: integerDigits,
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  }).format(seconds);
}

export function formatLapTime(seconds: number, locale: string): string {
  const milliseconds = Math.round(seconds * MILLISECONDS_PER_SECOND);
  const minutes = Math.floor(milliseconds / MILLISECONDS_PER_MINUTE);
  const rest = (milliseconds - minutes * MILLISECONDS_PER_MINUTE) / MILLISECONDS_PER_SECOND;

  return `${minutes}:${formatSeconds(rest, locale, 2)}`;
}

export function formatKilometers(meters: number, locale: string): string {
  return new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(
    meters / METERS_PER_KILOMETER,
  );
}

export function formatDate(date: string, locale: string): string {
  return new Intl.DateTimeFormat(locale, { dateStyle: "long", timeZone: "UTC" }).format(new Date(date));
}

export function formatClock(seconds: number, locale: string): string {
  const tenths = Math.round(seconds * TENTHS_PER_SECOND);
  const minutes = Math.floor(tenths / TENTHS_PER_MINUTE);
  const rest = (tenths - minutes * TENTHS_PER_MINUTE) / TENTHS_PER_SECOND;
  const digits = { minimumFractionDigits: 1, maximumFractionDigits: 1 };
  if (minutes === 0) {
    return new Intl.NumberFormat(locale, digits).format(rest);
  }

  return `${minutes}:${new Intl.NumberFormat(locale, { ...digits, minimumIntegerDigits: 2 }).format(rest)}`;
}

export function formatRunningClock(elapsed: number, lapTime: number, locale: string): string {
  if (elapsed >= lapTime) {
    return formatLapTime(lapTime, locale);
  }
  const lastTenth = Math.floor(lapTime * TENTHS_PER_SECOND) / TENTHS_PER_SECOND;

  return formatClock(Math.min(elapsed, lastTenth), locale);
}

export function formatGap(seconds: number, locale: string): string {
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
    signDisplay: "exceptZero",
  }).format(seconds);
}

export function formatGapTick(seconds: number, locale: string): string {
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
    signDisplay: "exceptZero",
  }).format(seconds);
}
