import { describe, expect, it } from "vitest";
import english from "../../messages/en.json";
import portuguese from "../../messages/pt-BR.json";

function keyPaths(value: unknown, path = ""): string[] {
  if (typeof value !== "object" || value === null) {
    return [path];
  }

  return Object.entries(value).flatMap(([key, child]) => keyPaths(child, path ? `${path}.${key}` : key));
}

describe("translation files", () => {
  it("pt-BR has every key that en has", () => {
    const portugueseKeys = new Set(keyPaths(portuguese));

    const missing = keyPaths(english).filter((key) => !portugueseKeys.has(key));

    expect(missing).toEqual([]);
  });

  it("en has every key that pt-BR has", () => {
    const englishKeys = new Set(keyPaths(english));

    const missing = keyPaths(portuguese).filter((key) => !englishKeys.has(key));

    expect(missing).toEqual([]);
  });

  it.each([english, portuguese])("keeps the seconds unit of the charts on the line of its value", (messages) => {
    expect(messages.Track.data.seconds).toBe("{value}\u00a0s");
  });
});
