from pathlib import Path

import numpy as np
from numpy.typing import NDArray

Floats = NDArray[np.float64]
FORCES = "postProcessing/forces/coefficient.dat"
RESIDUALS = "postProcessing/residuals/solverInfo.dat"
AUTOCORRELATION_WINDOWS = 5


def read_table(path: Path) -> tuple[list[str], list[list[str]]]:
    header: list[str] = []
    rows: list[list[str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            if "Time" in line:
                header = line.lstrip("# ").split()
            continue
        if line.strip():
            rows.append(line.split())
    return header, rows


def coefficient(run: Path, name: str) -> Floats:
    header, rows = read_table(run / FORCES)
    return np.array([float(row[header.index(name)]) for row in rows])


def residual(run: Path, field: str) -> Floats:
    header, rows = read_table(run / RESIDUALS)
    return np.array([float(row[header.index(f"{field}_initial")]) for row in rows])


def uncertainty(values: Floats) -> tuple[float, float]:
    centred = values - values.mean()
    count = len(centred)
    autocorrelation = np.correlate(centred, centred, "full")[count - 1 :] / count
    autocorrelation = autocorrelation / autocorrelation[0]
    tau = 1.0
    for lag in range(1, count):
        tau = 1 + 2 * float(autocorrelation[1 : lag + 1].sum())
        if lag >= AUTOCORRELATION_WINDOWS * tau:
            break
    return float(np.sqrt(np.var(values, ddof=1) * max(tau, 1) / count)), tau


def top_periods(values: Floats, count: int = 3) -> list[tuple[float, float]]:
    centred = values - values.mean()
    power = np.abs(np.fft.rfft(centred * np.hanning(len(centred)))) ** 2
    frequency = np.fft.rfftfreq(len(centred))
    power[0] = 0
    order = [index for index in np.argsort(power)[::-1] if frequency[index] > 0][:count]
    return [(round(1 / float(frequency[i]), 1), round(float(power[i] / power.sum()), 2)) for i in order]
