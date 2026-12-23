export const KMH_PER_METER_PER_SECOND = 3.6;

export function toKmh(metersPerSecond: number): number {
  return metersPerSecond * KMH_PER_METER_PER_SECOND;
}
