import io
import tarfile
from pathlib import Path

import pytest
from cfd_cases import pack, write_case

from neural_delta.cfd_results.archive import ArchiveRefusedError, extract_result


def archive_with(path: Path, *members: tuple[tarfile.TarInfo, bytes | None]) -> Path:
    with tarfile.open(path, "w:gz") as packed:
        for info, content in members:
            packed.addfile(info, io.BytesIO(content) if content is not None else None)
    return path


def regular_file(name: str, content: bytes = b"x") -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.size = len(content)
    return info, content


def link(name: str, target: str, kind: bytes) -> tuple[tarfile.TarInfo, None]:
    info = tarfile.TarInfo(name)
    info.type = kind
    info.linkname = target
    return info, None


def test_a_result_archive_is_extracted_with_the_same_tree(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=3)
    archive = pack(case, tmp_path / "result.tar.gz")

    extracted = extract_result(archive, tmp_path / "out")

    assert (extracted / "case-meta.json").read_bytes() == (case / "case-meta.json").read_bytes()
    assert (extracted / "postProcessing" / "forces" / "coefficient.dat").exists()


@pytest.mark.parametrize("name", ["/etc/passwd", "../escape.txt", "logs/../../escape.txt", "C:/escape.txt"])
def test_a_member_with_an_absolute_path_or_parent_segments_is_refused(tmp_path: Path, name: str) -> None:
    archive = archive_with(tmp_path / "bad.tar.gz", regular_file(name))

    with pytest.raises(ArchiveRefusedError, match="path"):
        extract_result(archive, tmp_path / "out")

    assert not (tmp_path / "escape.txt").exists()


@pytest.mark.parametrize("kind", [tarfile.SYMTYPE, tarfile.LNKTYPE])
def test_a_symbolic_or_hard_link_is_refused(tmp_path: Path, kind: bytes) -> None:
    archive = archive_with(tmp_path / "bad.tar.gz", regular_file("a.txt"), link("b.txt", "a.txt", kind))

    with pytest.raises(ArchiveRefusedError, match="link"):
        extract_result(archive, tmp_path / "out")


def test_a_device_or_fifo_member_is_refused(tmp_path: Path) -> None:
    info = tarfile.TarInfo("pipe")
    info.type = tarfile.FIFOTYPE
    archive = archive_with(tmp_path / "bad.tar.gz", (info, None))

    with pytest.raises(ArchiveRefusedError, match="special"):
        extract_result(archive, tmp_path / "out")


def test_an_archive_with_too_many_members_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("neural_delta.cfd_results.archive.MAXIMUM_MEMBERS", 2)
    archive = archive_with(tmp_path / "big.tar.gz", *(regular_file(f"f{index}.txt") for index in range(3)))

    with pytest.raises(ArchiveRefusedError, match="members"):
        extract_result(archive, tmp_path / "out")


def test_an_archive_that_would_extract_too_many_bytes_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("neural_delta.cfd_results.archive.MAXIMUM_EXTRACTED_BYTES", 10)
    archive = archive_with(tmp_path / "big.tar.gz", regular_file("f.txt", b"x" * 11))

    with pytest.raises(ArchiveRefusedError, match="bytes"):
        extract_result(archive, tmp_path / "out")


def test_a_file_that_is_not_a_gzip_tar_is_refused(tmp_path: Path) -> None:
    broken = tmp_path / "result.tar.gz"
    broken.write_bytes(b"not an archive")

    with pytest.raises(ArchiveRefusedError, match="tar"):
        extract_result(broken, tmp_path / "out")
