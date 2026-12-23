const MILLISECONDS_PER_SECOND = 1000;
const MILLISECONDS_PER_MINUTE = 60 * MILLISECONDS_PER_SECOND;
const METERS_PER_KILOMETER = 1000;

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
