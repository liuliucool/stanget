"""BaseCollector ABC and ValidationResult for the data collection framework."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime

import pandas as pd


def ensure_exchange_suffix(symbol: str) -> str:
    """Ensure symbol has an exchange suffix (.SH/.SZ/.BJ).

    Some AKShare APIs require the full symbol with exchange suffix.
    Infers the exchange from the stock code prefix if missing.
    """
    if "." in symbol:
        return symbol
    code = symbol.strip()
    if code.startswith("6"):
        return f"{code}.SH"
    elif code.startswith(("0", "3")):
        return f"{code}.SZ"
    elif code.startswith(("4", "8")):
        return f"{code}.BJ"
    return symbol


class ValidationResult:
    """Accumulates errors and warnings produced during data validation.

    ``is_valid`` is ``True`` unless at least one error has been added.
    """

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.is_valid: bool = True

    # ------------------------------------------------------------------
    # Mutation helpers
    # ------------------------------------------------------------------

    def add_error(self, msg: str) -> None:
        """Record a serious issue.  Sets ``is_valid`` to ``False``."""
        self.errors.append(msg)
        self.is_valid = False

    def add_warning(self, msg: str) -> None:
        """Record a minor issue.  ``is_valid`` remains ``True``."""
        self.warnings.append(msg)

    def merge(self, other: ValidationResult) -> None:
        """Merge another *ValidationResult* into this one."""
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        if other.errors:
            self.is_valid = False

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "is_valid": self.is_valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


class BaseCollector(ABC):
    """Abstract base class for all data collectors.

    Subclasses **must** set the following class attributes:

    * ``name`` -- unique identifier (e.g. ``"stock_zh_a_hist"``)
    * ``display_name`` -- human-readable Chinese name
    * ``description`` -- Chinese summary of what data this collector fetches
    * ``fields`` -- list of standard field names this collector produces
    * ``category`` -- logical grouping (e.g. ``"core_stock_apis"``)
    * ``target_table`` -- destination DB table name
    * ``params_schema`` -- JSON Schema describing configurable parameters

    Subclasses **must** implement:

    * ``collect(params) -> DataFrame``
    * ``map_fields(raw_df) -> DataFrame``
    """

    # --- class attributes (set by subclasses) ---
    name: str
    display_name: str
    description: str
    fields: list[str]
    category: str
    target_table: str
    params_schema: dict

    # --- anti-scrape / rate-limit / retry settings (override in subclasses) ---
    rate_limit: float = 0.5    # Request delay in seconds
    max_retries: int = 3       # Max retry attempts
    timeout: int = 30          # Per-request timeout in seconds

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    async def collect(self, params: dict) -> pd.DataFrame:
        """Execute data collection and return a raw DataFrame."""

    @abstractmethod
    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """Rename raw columns to standard field names."""

    # ------------------------------------------------------------------
    # Execution with rate limiting
    # ------------------------------------------------------------------

    async def execute(self, params: dict) -> pd.DataFrame:
        """Execute collection with rate limiting. No retry -- AKShare handles
        that internally.  This is the method the service layer should call.
        """
        self._current_params = dict(params)
        # Auto-add exchange suffix for AKShare APIs that need it
        if "symbol" in self._current_params:
            self._current_params["symbol"] = ensure_exchange_suffix(
                self._current_params["symbol"]
            )
        await asyncio.sleep(self.rate_limit)
        try:
            result = await self.collect(self._current_params)
        except (TypeError, KeyError):
            # AKShare raises TypeError/KeyError when API returns None for
            # stocks with no data (e.g., stock_financial_analysis_indicator_em
            # for delisted stocks). Treat as "no data" rather than error.
            return pd.DataFrame()
        if result is None:
            return pd.DataFrame()
        return result

    async def execute_incremental(
        self, params: dict, last_sync: datetime | None
    ) -> pd.DataFrame:
        """Execute incremental collection with rate limiting."""
        await asyncio.sleep(self.rate_limit)
        try:
            result = await self.collect_incremental(params, last_sync)
        except (TypeError, KeyError):
            return pd.DataFrame()
        if result is None:
            return pd.DataFrame()
        return result

    # ------------------------------------------------------------------
    # Default implementations
    # ------------------------------------------------------------------

    async def collect_incremental(
        self, params: dict, last_sync: datetime | None
    ) -> pd.DataFrame:
        """Collect only data newer than *last_sync*.

        The default implementation delegates to :meth:`collect` after
        injecting ``start_date`` derived from *last_sync*.
        If *last_sync* is ``None``, falls back to a full collect.
        """
        if last_sync is None:
            return await self.collect(params)
        adjusted = dict(params)
        adjusted.setdefault("start_date", last_sync.strftime("%Y%m%d"))
        return await self.collect(adjusted)

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        """Validate collected data.  Default returns a valid result."""
        return ValidationResult()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def get_default_params(self) -> dict:
        """Extract default values from ``params_schema``.

        Only properties that declare a ``"default"`` key are included.
        """
        defaults: dict = {}
        properties = self.params_schema.get("properties", {})
        for key, schema in properties.items():
            if "default" in schema:
                defaults[key] = schema["default"]
        return defaults
