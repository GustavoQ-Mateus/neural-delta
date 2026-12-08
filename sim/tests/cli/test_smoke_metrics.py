from neural_delta.cli.smoke import SAMPLE_COUNT, smoke_metrics


def test_same_seed_gives_identical_metrics() -> None:
    first = smoke_metrics(7, SAMPLE_COUNT)

    second = smoke_metrics(7, SAMPLE_COUNT)

    assert first == second


def test_different_seeds_give_different_metrics() -> None:
    first = smoke_metrics(7, SAMPLE_COUNT)

    second = smoke_metrics(8, SAMPLE_COUNT)

    assert first != second
