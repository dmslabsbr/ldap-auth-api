import logging
from typing import Optional


def configure_logging(level: int = logging.INFO) -> None:
    """Configure root logger with a sensible default format.

    Avoid logging secrets such as passwords or bind credentials.
    """
    if getattr(configure_logging, "_configured", False):
        return

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logging.getLogger("ldap3").setLevel(logging.WARNING)
    configure_logging._configured = True  # type: ignore[attr-defined]
