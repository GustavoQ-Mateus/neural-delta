"use client";

import { useSyncExternalStore } from "react";

export function useStoreValue<Value extends string | number | boolean>(
  subscribe: (listener: () => void) => () => void,
  read: () => Value,
): Value {
  return useSyncExternalStore(subscribe, read, read);
}
