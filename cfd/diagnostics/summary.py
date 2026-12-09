import sys
from pathlib import Path

import numpy as np
from series import coefficient, residual, top_periods, uncertainty

FIELDS = ("Ux", "Uy", "Uz", "k", "omega", "p")
COEFFICIENTS = ("Cd", "Cl", "Cs")


def summarise(label: str, run: Path, window: int) -> None:
    print(f"{label} window {window}")
    medians = {field: float(np.median(residual(run, field)[-window:])) for field in FIELDS}
    print("  residuals (median)  " + "  ".join(f"{field} {value:.1e}" for field, value in medians.items()))
    for name in COEFFICIENTS:
        values = coefficient(run, name)[-window:]
        mean = float(values.mean())
        error, tau = uncertainty(values)
        span = (values.max() - values.min()) / abs(mean) * 100
        print(f"  {name}: mean {mean: .5f} std {values.std():.5f} span {span:5.2f}% u {error:.5f} tau {tau:5.1f}")
        print(f"      periods (iterations, power share) {top_periods(values)}")


if __name__ == "__main__":
    for argument in sys.argv[2:]:
        label, path = argument.split("=", 1)
        summarise(label, Path(path), int(sys.argv[1]))
