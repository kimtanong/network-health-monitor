"""Bounded HTTP availability checks and local SQLite dashboard."""
from .monitor import check, summarize
__all__ = ["check","summarize"]
