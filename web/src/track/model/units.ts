export const KMH_PER_METER_PER_SECOND = 3.6;

export function toKmh(metersPerSecond: number): number {
  return metersPerSecond * KMH_PER_METER_PER_SECOND;
}

const MILLISECONDS_PER_SECOND = 1000;

export function toMillis(seconds: number): number {
  return Math.round(seconds * MILLISECONDS_PER_SECOND);
}

const CELSIUS_OFFSET = 273.15;

export function toCelsius(kelvin: number): number {
  return kelvin - CELSIUS_OFFSET;
}

export const PERCENT = 100;
