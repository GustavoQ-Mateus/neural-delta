import random

SAMPLE_COUNT = 10_000
QUADRANTS_PER_CIRCLE = 4


def smoke_metrics(seed: int, sample_count: int) -> dict[str, float]:
    generator = random.Random(seed)
    squared_radii = [generator.random() ** 2 + generator.random() ** 2 for _ in range(sample_count)]
    inside_circle = sum(1 for squared_radius in squared_radii if squared_radius <= 1)
    return {
        "pi_estimate": QUADRANTS_PER_CIRCLE * inside_circle / sample_count,
        "mean_squared_radius": sum(squared_radii) / sample_count,
    }
