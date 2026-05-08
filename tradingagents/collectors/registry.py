"""Collector Registry -- manages all collector classes."""

from __future__ import annotations


class CollectorRegistry:
    """Registry for all collector classes.

    Collectors register themselves at import time via :meth:`register`.
    """

    def __init__(self) -> None:
        self._collectors: dict[str, type] = {}

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def register(self, collector_cls: type) -> None:
        """Register a collector class.  Called at module load time."""
        self._collectors[collector_cls.name] = collector_cls

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------

    def get(self, name: str) -> type:
        """Get a collector class by name.  Raises ``KeyError`` if not found."""
        if name not in self._collectors:
            raise KeyError(f"Unknown collector: {name}")
        return self._collectors[name]

    # ------------------------------------------------------------------
    # Listing
    # ------------------------------------------------------------------

    def list_all(self) -> list[type]:
        """Return all registered collector classes."""
        return list(self._collectors.values())

    def list_by_category(self, category: str) -> list[type]:
        """Return collectors filtered by *category*."""
        return [c for c in self._collectors.values() if c.category == category]

    def list_enabled(self) -> list[type]:
        """Return all collectors (enabled check happens at service layer)."""
        return self.list_all()


# Module-level singleton
registry = CollectorRegistry()
