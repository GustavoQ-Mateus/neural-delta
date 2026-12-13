import gzip
import tarfile
from pathlib import Path, PurePosixPath, PureWindowsPath

MAXIMUM_MEMBERS = 1_000
MAXIMUM_EXTRACTED_BYTES = 2 * 1024**3
PARENT_SEGMENT = ".."


class ArchiveRefusedError(Exception):
    def __init__(self, archive: Path, reason: str) -> None:
        super().__init__(f"result archive {archive.name} refused: {reason}")
        self.reason = reason


def extract_result(archive: Path, destination: Path) -> Path:
    try:
        with tarfile.open(archive, "r:gz") as packed:
            members = packed.getmembers()
            _refuse_unsafe(archive, members)
            destination.mkdir(parents=True, exist_ok=True)
            packed.extractall(destination, members=members, filter="data")
    except (tarfile.TarError, gzip.BadGzipFile, EOFError) as error:
        raise ArchiveRefusedError(archive, f"not a readable gzip tar file ({error})") from None
    return destination


def _refuse_unsafe(archive: Path, members: list[tarfile.TarInfo]) -> None:
    if len(members) > MAXIMUM_MEMBERS:
        raise ArchiveRefusedError(archive, f"more than {MAXIMUM_MEMBERS} members")
    for member in members:
        if _is_unsafe_path(member.name):
            raise ArchiveRefusedError(archive, f"unsafe path in member {member.name}")
        if member.issym() or member.islnk():
            raise ArchiveRefusedError(archive, f"link member {member.name}")
        if not (member.isfile() or member.isdir()):
            raise ArchiveRefusedError(archive, f"special file member {member.name}")
    if sum(member.size for member in members if member.isfile()) > MAXIMUM_EXTRACTED_BYTES:
        raise ArchiveRefusedError(archive, f"would extract more than {MAXIMUM_EXTRACTED_BYTES} bytes")


def _is_unsafe_path(name: str) -> bool:
    posix, windows = PurePosixPath(name), PureWindowsPath(name)
    return (
        posix.is_absolute()
        or windows.is_absolute()
        or bool(windows.drive)
        or PARENT_SEGMENT in posix.parts
        or PARENT_SEGMENT in windows.parts
    )
