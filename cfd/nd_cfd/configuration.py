import json
import tarfile
from pathlib import Path

CHECKPOINT_MARKER = "case-configuration.txt"
RESULT_META_MEMBER = "case-meta.json"
RESULT_META_FIELD = "case_configuration"


def mark_checkpoint(checkpoints: Path, case_configuration: str) -> None:
    checkpoints.mkdir(parents=True, exist_ok=True)
    (checkpoints / CHECKPOINT_MARKER).write_text(case_configuration, encoding="utf-8")


def checkpoint_is_current(checkpoints: Path, case_configuration: str) -> bool:
    marker = checkpoints / CHECKPOINT_MARKER
    return marker.is_file() and marker.read_text(encoding="utf-8") == case_configuration


def result_is_current(archive: Path, case_configuration: str) -> bool:
    if not archive.is_file():
        return False
    try:
        with tarfile.open(archive) as opened:
            member = opened.extractfile(RESULT_META_MEMBER)
            if member is None:
                return False
            meta = json.load(member)
    except KeyError, tarfile.TarError, json.JSONDecodeError:
        return False
    return meta.get(RESULT_META_FIELD) == case_configuration
