"""Minimal smoke test for the airline-delay-intelligence package.

Kept dependency-free on purpose: it only exercises a stdlib-only helper so the
suite can be verified quickly without installing the full analytics stack.
"""

import logging
import sys
from pathlib import Path

# Allow ``pytest tests/`` to import the repo-local ``src`` package regardless of
# how pytest was invoked (no ``tests/__init__.py`` / pyproject in this repo).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.logging import setup_logging  # noqa: E402


def test_setup_logging_returns_configured_logger():
    logger = setup_logging(name="smoke-test")
    assert isinstance(logger, logging.Logger)
    assert logger.name == "smoke-test"
    assert logger.level == logging.INFO
    assert any(isinstance(h, logging.StreamHandler) for h in logger.handlers)
