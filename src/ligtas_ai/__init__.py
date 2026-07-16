"""LIGTAS-AI offline disaster-preparedness retrieval package."""

from typing import Any

__all__ = ["create_app"]
__version__ = "0.1.0"


def create_app(*args: Any, **kwargs: Any) -> Any:
    """Lazily import FastAPI so lightweight research helpers stay importable."""

    from .api import create_app as factory

    return factory(*args, **kwargs)
