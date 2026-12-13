import json
import tarfile
from pathlib import Path

from nd_cfd import configuration


def write_result(archive: Path, meta: dict[str, object] | None) -> None:
    archive.parent.mkdir(parents=True, exist_ok=True)
    source = archive.parent / "source"
    source.mkdir()
    if meta is not None:
        (source / "case-meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (source / "other.txt").write_text("x", encoding="utf-8")
    with tarfile.open(archive, "w:gz") as opened:
        for member in sorted(source.iterdir()):
            opened.add(member, arcname=member.name)


def test_checkpoint_with_the_same_key_is_current(tmp_path: Path) -> None:
    configuration.mark_checkpoint(tmp_path / "checkpoint", "key-a")

    assert configuration.checkpoint_is_current(tmp_path / "checkpoint", "key-a")


def test_checkpoint_with_another_key_is_not_current(tmp_path: Path) -> None:
    configuration.mark_checkpoint(tmp_path / "checkpoint", "key-a")

    assert not configuration.checkpoint_is_current(tmp_path / "checkpoint", "key-b")


def test_checkpoint_without_a_marker_is_not_current_even_for_the_empty_key(tmp_path: Path) -> None:
    (tmp_path / "checkpoint").mkdir()

    assert not configuration.checkpoint_is_current(tmp_path / "checkpoint", "")


def test_result_with_the_same_key_is_current(tmp_path: Path) -> None:
    write_result(tmp_path / "result" / "result.tar.gz", {"case_configuration": "key-a"})

    assert configuration.result_is_current(tmp_path / "result" / "result.tar.gz", "key-a")


def test_result_with_another_key_is_not_current(tmp_path: Path) -> None:
    write_result(tmp_path / "result" / "result.tar.gz", {"case_configuration": "key-a"})

    assert not configuration.result_is_current(tmp_path / "result" / "result.tar.gz", "key-b")


def test_result_without_the_key_field_is_not_current(tmp_path: Path) -> None:
    write_result(tmp_path / "result" / "result.tar.gz", {"mode": "CORNER_MODE"})

    assert not configuration.result_is_current(tmp_path / "result" / "result.tar.gz", "key-a")


def test_result_without_the_meta_file_is_not_current(tmp_path: Path) -> None:
    write_result(tmp_path / "result" / "result.tar.gz", None)

    assert not configuration.result_is_current(tmp_path / "result" / "result.tar.gz", "key-a")


def test_missing_or_broken_result_is_not_current(tmp_path: Path) -> None:
    broken = tmp_path / "broken.tar.gz"
    broken.write_bytes(b"not an archive")

    assert not configuration.result_is_current(tmp_path / "missing.tar.gz", "key-a")
    assert not configuration.result_is_current(broken, "key-a")
