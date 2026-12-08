import logging
import sys
from pathlib import Path

import structlog
from structlog.typing import EventDict, Processor, WrappedLogger

from neural_delta.platform.config import LogLevel

HOME_PLACEHOLDER = "~"
THIRD_PARTY_MINIMUM_LEVEL = logging.WARNING


def configure_logging(level: LogLevel) -> None:
    minimum_level = logging.getLevelNamesMapping()[level.value]
    context_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
    ]
    rendering_processors: list[Processor] = [
        structlog.processors.format_exc_info,
        _redact_home_directory,
        structlog.processors.JSONRenderer(),
    ]
    structlog.configure(
        processors=[*context_processors, *rendering_processors],
        wrapper_class=structlog.make_filtering_bound_logger(minimum_level),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=False,
    )
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=context_processors,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, *rendering_processors],
        )
    )
    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(max(minimum_level, THIRD_PARTY_MINIMUM_LEVEL))
    logging.captureWarnings(True)


def _redact_home_directory(_logger: WrappedLogger, _method_name: str, event_dict: EventDict) -> EventDict:
    home = Path.home()
    if home == Path(home.anchor):
        return event_dict
    spellings = (str(home), home.as_posix())
    for key, value in event_dict.items():
        if not isinstance(value, str):
            continue
        for spelling in spellings:
            value = value.replace(spelling, HOME_PLACEHOLDER)
        event_dict[key] = value
    return event_dict
