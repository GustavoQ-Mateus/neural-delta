const ROWS = 2;

export function labelPositions(cars: number[], gap: number): number[] {
  return cars.reduce<number[]>((labels, car, rank) => {
    const ahead = rank < ROWS ? Infinity : labels[rank - ROWS] - gap;

    return [...labels, Math.min(car, ahead)];
  }, []);
}
