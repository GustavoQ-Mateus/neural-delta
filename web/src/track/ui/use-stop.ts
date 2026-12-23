"use client";

import type { LapModel } from "../model/lap-model";
import { stopAt } from "../model/lap-timing";
import { useStoreValue } from "./use-store-value";

export function useStop({ cursor, samples, length }: LapModel): number {
  return useStoreValue(cursor.subscribe, () => stopAt(samples, cursor.get(), length));
}
