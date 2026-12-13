import sys
from pathlib import Path

import numpy as np
from series import coefficient, residual, uncertainty

ANALYSED_WINDOW = 1500
LIMITS = (("0.5% Cd", 0.005), ("1% Cd", 0.01), ("2% Cd", 0.02))
HALF_WINDOWS = (500, 1000, 1500)
RESIDUAL_FIELDS = ("Ux", "Uy", "Uz", "k", "omega", "p")
PLATEAU = 500
COVERAGE_FACTOR = 2


def required_iterations(run: Path) -> None:
    mean_cd = float(coefficient(run, "Cd")[-ANALYSED_WINDOW:].mean())
    for name in ("Cd", "Cl"):
        values = coefficient(run, name)[-ANALYSED_WINDOW:]
        _, tau = uncertainty(values)
        variance = float(np.var(values, ddof=1))
        for label, fraction in LIMITS:
            limit = fraction * mean_cd
            needed = COVERAGE_FACTOR**2 * variance * tau / limit**2
            print(f"  {name}: std {np.sqrt(variance):.4f} tau {tau:5.1f} limit {label} -> N = {needed:8.0f}")


def stationarity(run: Path) -> None:
    for name in ("Cd", "Cl"):
        for window in HALF_WINDOWS:
            values = coefficient(run, name)[-window:]
            half = len(values) // 2
            first, second = values[:half], values[half:]
            combined = np.hypot(uncertainty(first)[0], uncertainty(second)[0])
            difference = abs(first.mean() - second.mean())
            ratio = difference / combined
            print(f"  {name} window {window:5d}: diff {difference:.5f} u {combined:.5f} ratio {ratio:4.1f}")


def residual_drop(run: Path) -> None:
    drops: list[str] = []
    for field in RESIDUAL_FIELDS:
        values = residual(run, field)
        drops.append(f"{field} {np.log10(values[0] / np.median(values[-PLATEAU:])):.1f}")
    print("  orders of residual drop: " + " ".join(drops))


if __name__ == "__main__":
    for argument in sys.argv[1:]:
        label, path = argument.split("=", 1)
        print(f"== {label}")
        required_iterations(Path(path))
        stationarity(Path(path))
        residual_drop(Path(path))
