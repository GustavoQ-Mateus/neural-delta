import { useCallback, useEffect, useState } from "react";

export function useDismissal() {
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    if (dismissed) {
      return;
    }
    const dismiss = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setDismissed(true);
      }
    };
    window.addEventListener("keydown", dismiss);

    return () => window.removeEventListener("keydown", dismiss);
  }, [dismissed]);

  const restore = useCallback(() => setDismissed(false), []);

  return { dismissed, restore };
}
