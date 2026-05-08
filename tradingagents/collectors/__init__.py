"""Data collectors for A-share market data."""

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.registry import CollectorRegistry, registry

__all__ = ["BaseCollector", "CollectorRegistry", "ValidationResult", "registry"]
