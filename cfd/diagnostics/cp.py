import sys

import numpy as np

HIGH_THRESHOLDS = (1.05, 2.0)
LOW_THRESHOLDS = (-5.0, -10.0)
EXTREMES = 6


def report(label: str, path: str) -> None:
    x, y, z, cp = np.loadtxt(path, comments="#").T
    print(f"== {label}: faces {len(cp)} Cp min {cp.min():.2f} max {cp.max():.2f}")
    for threshold in HIGH_THRESHOLDS:
        mask = cp > threshold
        print(f"  Cp>{threshold}: {int(mask.sum())} faces ({mask.mean() * 100:.3f}%)")
    for threshold in LOW_THRESHOLDS:
        mask = cp < threshold
        print(f"  Cp<{threshold}: {int(mask.sum())} faces ({mask.mean() * 100:.3f}%)")
    for index in np.argsort(cp)[:EXTREMES]:
        print(f"  lowest: x {x[index]:.3f} y {y[index]:.3f} z {z[index]:.3f} Cp {cp[index]:.2f}")


if __name__ == "__main__":
    for label, path in zip(sys.argv[1::2], sys.argv[2::2], strict=True):
        report(label, path)
