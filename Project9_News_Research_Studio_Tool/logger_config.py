"""Dedicated project-only rotating logs, without root-handler duplication."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import RLock

_LOCK = RLock()
LOG_FILE = Path(__file__).resolve().parent / "logs" / "news_research.log"

def setup_logging():
    with _LOCK:
        logger = logging.getLogger("project9")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        if not any(getattr(h, "_p9_console", False) for h in logger.handlers):
            console = logging.StreamHandler()
            console._p9_console = True
            console.setFormatter(formatter)
            logger.addHandler(console)
        if not any(getattr(h, "_p9_file", False) for h in logger.handlers):
            try:
                LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
                file = RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=3, encoding="utf-8")
                file._p9_file = True
                file.setFormatter(formatter)
                logger.addHandler(file)
            except OSError:
                logger.warning("Persistent log unavailable; console logging continues.")
        return logger
