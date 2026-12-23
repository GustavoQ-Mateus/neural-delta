const ROWS = 2;

export function labelPositions(cars: number[], gap: number): number[] {
  const behind = cars.reduce<number[]>((labels, car, rank) => {
    const ahead = rank < ROWS ? Infinity : labels[rank - ROWS] - gap;

    return [...labels, Math.min(car, ahead)];
  }, []);

  return behind.reduceRight<number[]>((labels, label, rank) => {
    labels[rank] = Math.max(label, rank + ROWS < behind.length ? labels[rank + ROWS] + gap : 0);

    return labels;
  }, new Array<number>(behind.length));
}
