from pathlib import Path

import pytest

from test_body.generate import write_test_body


@pytest.fixture
def geometry_file(tmp_path: Path) -> Path:
    return write_test_body(tmp_path / "geometry")
