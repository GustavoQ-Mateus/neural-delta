"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import type { Size } from "../model/map-projection";

export function useElementSize<Element extends HTMLElement>(): { ref: RefObject<Element | null>; size: Size } {
  const ref = useRef<Element>(null);
  const [size, setSize] = useState<Size>({ width: 0, height: 0 });

  useEffect(() => {
    const element = ref.current;
    if (!element) {
      return;
    }

    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      setSize({ width, height });
    });
    observer.observe(element);

    return () => observer.disconnect();
  }, []);

  return { ref, size };
}
