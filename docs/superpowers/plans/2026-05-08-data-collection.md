# 数据采集管理系统实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a data collection management system where data is collected from AKShare into local SQLite, and agents read from DB instead of calling APIs directly.

**Architecture:** Collectors are plugin-based async classes (one per AKShare API). Data flows: Collector → validate → map_fields → upsert to SQLite. Agents read via a new `sqlite` vendor in the routing layer. Admin controls everything via a web UI.

**Tech Stack:** Python 3.10+, SQLAlchemy, asyncio, pandas, AKShare, FastAPI, Vue 3, Element Plus

---

## File Structure

### New files to create

| File | Responsibility |
|------|---------------|
| `tradingagents/collectors/__init__.py` | Package init |
| `tradingagents/collectors/base.py` | BaseCollector ABC, ValidationResult |
| `tradingagents/collectors/registry.py` | Auto-discovery and registration of collectors |
| `tradingagents/collectors/field_maps.py` | TABLE_SCHEMAS, AKSHARE_FIELD_MAPS |
| `tradingagents/collectors/validators.py` | BaseValidator with reusable rules |
| `tradingagents/collectors/implementations/__init__.py` | Package init |
| `tradingagents/collectors/implementations/stock_ohlcv.py` | OHLCV collector |
| `tradingagents/collectors/implementations/fundamentals_ind.py` | Financial indicators |
| `tradingagents/collectors/implementations/balance_sheet.py` | Balance sheet |
| `tradingagents/collectors/implementations/cashflow.py` | Cash flow |
| `tradingagents/collectors/implementations/income_statement.py` | Income statement |
| `tradingagents/collectors/implementations/news.py` | Stock news |
| `tradingagents/collectors/implementations/insider.py` | Insider transactions |
| `tradingagents/collectors/implementations/lhb.py` | Dragon tiger list |
| `tradingagents/collectors/implementations/margin_sse.py` | Shanghai margin |
| `tradingagents/collectors/implementations/margin_szse.py` | Shenzhen margin |
| `tradingagents/collectors/implementations/northbound.py` | Northbound capital |
| `tradingagents/collectors/implementations/block_trade.py` | Block trades |
| `tradingagents/collectors/implementations/pledge.py` | Share pledge |
| `tradingagents/collectors/implementations/institutional.py` | Institutional holdings |
| `tradingagents/collectors/implementations/sector.py` | Sector/industry |
| `tradingagents/collectors/implementations/dividend.py` | Dividend history |
| `tradingagents/collectors/implementations/weibo.py` | Weibo sentiment |
| `tradingagents/dataflows/sqlite_store.py` | SQLite vendor for agent reads |
| `tradingagents/dataflows/db_models.py` | SQLAlchemy models for all data tables |
| `web/backend/services/collector_service.py` | Collector orchestration service |
| `web/backend/routers/collectors.py` | API endpoints |
| `web/backend/schemas.py` (modify) | Add collector schemas |
| `web/backend/main.py` (modify) | Register collectors router |
| `web/frontend/src/views/DataCollect.vue` | Admin collection page |
| `web/frontend/src/router/index.ts` (modify) | Add route |

---

### Task 1: Database Models

**Files:**
- Create: `tradingagents/dataflows/db_models.py`
- Test: `tests/test_db_models.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_db_models.py
"""Test data collection database models."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from tradingagents.dataflows.db_models import (
    DataCollectionBase,
    CollectorRegistry,
    CollectionLog,
    StockOHLCV,
    StockFundamentals,
    StockBalanceSheet,
    StockCashflow,
    StockIncomeStatement,
    StockNews,
    StockInsiderTransaction,
    StockLHB,
    StockMargin,
    StockNorthbound,
    StockBlockTrade,
    StockPledge,
    StockInstitutional,
    StockSector,
    StockDividend,
    StockWeiboSentiment,
)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    DataCollectionBase.metadata.create_all(bind=engine)
    session = Session(engine)
    yield session
    session.close()


class TestCollectorRegistry:
    def test_create_collector(self, db):
        c = CollectorRegistry(
            name="stock_zh_a_hist",
            display_name="A股日线行情",
            category="core_stock_apis",
            params_schema={"symbol": {"type": "string"}},
            default_params={"adjust": "qfq"},
            target_table="stock_ohlcv",
            akshare_func="stock_zh_a_hist",
        )
        db.add(c)
        db.commit()
        assert c.id is not None
        assert c.is_enabled is True

    def test_unique_name(self, db):
        from sqlalchemy.exc import IntegrityError
        c1 = CollectorRegistry(name="test", display_name="T", category="x",
                               params_schema={}, default_params={},
                               target_table="t", akshare_func="f")
        c2 = CollectorRegistry(name="test", display_name="T2", category="x",
                               params_schema={}, default_params={},
                               target_table="t", akshare_func="f")
        db.add(c1)
        db.commit()
        db.add(c2)
        with pytest.raises(IntegrityError):
            db.commit()


class TestCollectionLog:
    def test_create_log(self, db):
        c = CollectorRegistry(name="test", display_name="T", category="x",
                              params_schema={}, default_params={},
                              target_table="t", akshare_func="f")
        db.add(c)
        db.commit()
        log = CollectionLog(collector_id=c.id, status="success", records_count=100)
        db.add(log)
        db.commit()
        assert log.id is not None


class TestDataTables:
    def test_stock_ohlcv_upsert(self, db):
        row = StockOHLCV(symbol="600519", date="2026-05-08",
                         open=100.0, high=105.0, low=98.0, close=103.0,
                         volume=1000000, turnover_rate=1.5)
        db.add(row)
        db.commit()
        assert row.id is not None
        assert row.collected_at is not None

    def test_stock_ohlcv_unique_constraint(self, db):
        from sqlalchemy.exc import IntegrityError
        r1 = StockOHLCV(symbol="600519", date="2026-05-08", close=100.0)
        r2 = StockOHLCV(symbol="600519", date="2026-05-08", close=105.0)
        db.add(r1)
        db.commit()
        db.add(r2)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_all_data_tables_creatable(self, db):
        """All data tables should be created without errors."""
        tables = DataCollectionBase.metadata.tables
        expected = [
            "collector_registry", "collection_log",
            "stock_ohlcv", "stock_fundamentals", "stock_balance_sheet",
            "stock_cashflow", "stock_income_statement", "stock_news",
            "stock_insider_transactions", "stock_lhb", "stock_margin",
            "stock_northbound", "stock_block_trade", "stock_pledge",
            "stock_institutional", "stock_sector", "stock_dividend",
            "stock_weibo_sentiment",
        ]
        for name in expected:
            assert name in tables, f"Table {name} not found"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_db_models.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement db_models.py**

Create `tradingagents/dataflows/db_models.py` with:
- `DataCollectionBase = declarative_base()` — separate from web backend's Base
- `CollectorRegistry` model — all fields from spec
- `CollectionLog` model — all fields from spec
- 15 data table models (`StockOHLCV`, `StockFundamentals`, etc.)
- Each data table has `collected_at` with server_default and `UniqueConstraint`
- Use `__table_args__ = (UniqueConstraint('symbol', 'date'),)` pattern

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_db_models.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/dataflows/db_models.py tests/test_db_models.py
git commit -m "feat(collectors): add database models for data collection"
```

---

### Task 2: BaseCollector + ValidationResult

**Files:**
- Create: `tradingagents/collectors/__init__.py`
- Create: `tradingagents/collectors/base.py`
- Create: `tradingagents/collectors/implementations/__init__.py`
- Test: `tests/test_collector_base.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_collector_base.py
"""Test BaseCollector and ValidationResult."""
import pytest
import pandas as pd
from tradingagents.collectors.base import BaseCollector, ValidationResult


class TestValidationResult:
    def test_default_valid(self):
        v = ValidationResult()
        assert v.is_valid is True
        assert len(v.errors) == 0
        assert len(v.warnings) == 0

    def test_add_error(self):
        v = ValidationResult()
        v.add_error("bad data")
        assert v.is_valid is False
        assert "bad data" in v.errors

    def test_add_warning(self):
        v = ValidationResult()
        v.add_warning("minor issue")
        assert v.is_valid is True  # warnings don't invalidate
        assert "minor issue" in v.warnings

    def test_merge(self):
        v1 = ValidationResult()
        v1.add_warning("w1")
        v2 = ValidationResult()
        v2.add_error("e1")
        v1.merge(v2)
        assert v1.is_valid is False
        assert "w1" in v1.warnings
        assert "e1" in v1.errors


class TestBaseCollector:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            BaseCollector()

    def test_concrete_collector(self):
        class MyCollector(BaseCollector):
            name = "test"
            display_name = "Test"
            category = "test"
            target_table = "test_table"
            params_schema = {"symbol": {"type": "string", "required": True}}

            async def collect(self, params):
                return pd.DataFrame({"a": [1, 2]})

            def map_fields(self, raw_df):
                return raw_df.rename(columns={"a": "b"})

            def validate(self, df):
                return ValidationResult()

        c = MyCollector()
        assert c.name == "test"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_collector_base.py -v`
Expected: FAIL

- [ ] **Step 3: Implement base.py**

Create the package files and `base.py` with:
- `ValidationResult` class with `errors`, `warnings`, `is_valid`, `add_error()`, `add_warning()`, `merge()`, `to_dict()`
- `BaseCollector` ABC with:
  - Class attributes: `name`, `display_name`, `category`, `target_table`, `params_schema`
  - `async collect(params) -> pd.DataFrame` (abstract)
  - `async collect_incremental(params, last_sync) -> pd.DataFrame` (default: calls collect with adjusted params)
  - `map_fields(raw_df) -> pd.DataFrame` (abstract)
  - `validate(df) -> ValidationResult` (default: returns valid)
  - `get_default_params() -> dict` helper

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_collector_base.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/collectors/ tests/test_collector_base.py
git commit -m "feat(collectors): add BaseCollector ABC and ValidationResult"
```

---

### Task 3: Field Maps + Validators

**Files:**
- Create: `tradingagents/collectors/field_maps.py`
- Create: `tradingagents/collectors/validators.py`
- Test: `tests/test_validators.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_validators.py
"""Test data validators."""
import pytest
import pandas as pd
from tradingagents.collectors.validators import BaseValidator


class TestBaseValidator:
    def setup_method(self):
        self.v = BaseValidator()

    def test_check_required_fields_pass(self):
        df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
        result = self.v.check_required_fields(df, ["a", "b"])
        assert result.is_valid is True

    def test_check_required_fields_fail(self):
        df = pd.DataFrame({"a": [1, None], "b": [3, 4]})
        result = self.v.check_required_fields(df, ["a"])
        assert result.is_valid is False
        assert len(result.warnings) > 0

    def test_check_numeric_range_pass(self):
        df = pd.DataFrame({"pe": [10.0, 20.0, 30.0]})
        result = self.v.check_numeric_range(df, "pe", -100, 1000)
        assert result.is_valid is True

    def test_check_numeric_range_fail(self):
        df = pd.DataFrame({"pe": [10.0, -2000.0]})
        result = self.v.check_numeric_range(df, "pe", -100, 1000)
        assert result.is_valid is False

    def test_check_no_negatives_pass(self):
        df = pd.DataFrame({"volume": [100, 200, 300]})
        result = self.v.check_no_negatives(df, ["volume"])
        assert result.is_valid is True

    def test_check_no_negatives_fail(self):
        df = pd.DataFrame({"volume": [100, -50]})
        result = self.v.check_no_negatives(df, ["volume"])
        assert result.is_valid is False

    def test_check_ohlc_logic_pass(self):
        df = pd.DataFrame({
            "open": [100.0], "high": [105.0], "low": [98.0], "close": [103.0]
        })
        result = self.v.check_ohlc_logic(df)
        assert result.is_valid is True

    def test_check_ohlc_logic_fail(self):
        df = pd.DataFrame({
            "open": [100.0], "high": [95.0], "low": [98.0], "close": [103.0]
        })
        result = self.v.check_ohlc_logic(df)
        assert result.is_valid is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_validators.py -v`
Expected: FAIL

- [ ] **Step 3: Implement field_maps.py + validators.py**

`field_maps.py`:
- `TABLE_SCHEMAS` dict — defines standard columns for each of the 15 data tables
- `AKSHARE_FIELD_MAPS` dict — maps each AKShare function's raw column names to standard names

`validators.py`:
- `BaseValidator` class with:
  - `check_required_fields(df, cols)` — null check
  - `check_numeric_range(df, col, min, max)` — range check
  - `check_no_negatives(df, cols)` — negative check
  - `check_ohlc_logic(df)` — high>=open/close, low<=open/close
  - `validate(df, table_name)` — run all applicable checks, return ValidationResult

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_validators.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/collectors/field_maps.py tradingagents/collectors/validators.py tests/test_validators.py
git commit -m "feat(collectors): add field maps and data validators"
```

---

### Task 4: Collector Registry

**Files:**
- Create: `tradingagents/collectors/registry.py`
- Test: `tests/test_collector_registry.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_collector_registry.py
"""Test collector registry."""
import pytest
from tradingagents.collectors.registry import CollectorRegistry as Registry


class TestCollectorRegistry:
    def test_register_and_get(self):
        reg = Registry()
        class FakeCollector:
            name = "test_collector"
            display_name = "Test"
        reg.register(FakeCollector)
        assert reg.get("test_collector") is FakeCollector

    def test_get_unknown_raises(self):
        reg = Registry()
        with pytest.raises(KeyError):
            reg.get("nonexistent")

    def test_list_all(self):
        reg = Registry()
        class A:
            name = "a"
        class B:
            name = "b"
        reg.register(A)
        reg.register(B)
        names = [c.name for c in reg.list_all()]
        assert "a" in names
        assert "b" in names

    def test_list_by_category(self):
        reg = Registry()
        class A:
            name = "a"
            category = "cat1"
        class B:
            name = "b"
            category = "cat2"
        reg.register(A)
        reg.register(B)
        cat1 = reg.list_by_category("cat1")
        assert len(cat1) == 1
        assert cat1[0].name == "a"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_collector_registry.py -v`
Expected: FAIL

- [ ] **Step 3: Implement registry.py**

```python
class CollectorRegistry:
    """Registry for all collector classes."""
    _collectors: dict[str, type] = {}

    def register(self, collector_cls):
        self._collectors[collector_cls.name] = collector_cls

    def get(self, name: str) -> type:
        if name not in self._collectors:
            raise KeyError(f"Unknown collector: {name}")
        return self._collectors[name]

    def list_all(self) -> list[type]:
        return list(self._collectors.values())

    def list_by_category(self, category: str) -> list[type]:
        return [c for c in self._collectors.values() if c.category == category]

# Module-level singleton
registry = CollectorRegistry()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_collector_registry.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/collectors/registry.py tests/test_collector_registry.py
git commit -m "feat(collectors): add collector registry"
```

---

### Task 5: Existing 9 Collectors (wrapping current AKShare functions)

**Files:**
- Create: `tradingagents/collectors/implementations/stock_ohlcv.py`
- Create: `tradingagents/collectors/implementations/fundamentals_ind.py`
- Create: `tradingagents/collectors/implementations/balance_sheet.py`
- Create: `tradingagents/collectors/implementations/cashflow.py`
- Create: `tradingagents/collectors/implementations/income_statement.py`
- Create: `tradingagents/collectors/implementations/news.py`
- Create: `tradingagents/collectors/implementations/insider.py`
- Test: `tests/test_existing_collectors.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_existing_collectors.py
"""Test existing 9 collector implementations."""
import pytest
from tradingagents.collectors.implementations.stock_ohlcv import StockOHLCVCollector
from tradingagents.collectors.implementations.fundamentals_ind import FundamentalsIndCollector
from tradingagents.collectors.implementations.balance_sheet import BalanceSheetCollector
from tradingagents.collectors.implementations.cashflow import CashflowCollector
from tradingagents.collectors.implementations.income_statement import IncomeStatementCollector
from tradingagents.collectors.implementations.news import NewsCollector
from tradingagents.collectors.implementations.insider import InsiderCollector


class TestCollectorStructure:
    """Test that all collectors have required attributes."""

    @pytest.mark.parametrize("cls", [
        StockOHLCVCollector, FundamentalsIndCollector, BalanceSheetCollector,
        CashflowCollector, IncomeStatementCollector, NewsCollector, InsiderCollector,
    ])
    def test_has_required_attrs(self, cls):
        c = cls()
        assert hasattr(c, "name")
        assert hasattr(c, "display_name")
        assert hasattr(c, "category")
        assert hasattr(c, "target_table")
        assert hasattr(c, "params_schema")
        assert callable(getattr(c, "collect", None))
        assert callable(getattr(c, "map_fields", None))
        assert callable(getattr(c, "validate", None))

    def test_ohlcv_collector_config(self):
        c = StockOHLCVCollector()
        assert c.name == "stock_zh_a_hist"
        assert c.target_table == "stock_ohlcv"
        assert "symbol" in c.params_schema

    def test_ohlcv_map_fields(self):
        import pandas as pd
        c = StockOHLCVCollector()
        raw = pd.DataFrame({
            "日期": ["2026-05-08"], "开盘": [100.0], "收盘": [103.0],
            "最高": [105.0], "最低": [98.0], "成交量": [1000], "换手率": [1.5],
        })
        mapped = c.map_fields(raw)
        assert "date" in mapped.columns
        assert "open" in mapped.columns
        assert "turnover_rate" in mapped.columns
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_existing_collectors.py -v`
Expected: FAIL

- [ ] **Step 3: Implement 7 collector files**

Each collector follows the same pattern:

```python
# stock_ohlcv.py
from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator
import asyncio
import pandas as pd

class StockOHLCVCollector(BaseCollector):
    name = "stock_zh_a_hist"
    display_name = "A股日线行情"
    category = "core_stock_apis"
    target_table = "stock_ohlcv"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
        "start_date": {"type": "string", "description": "开始日期YYYYMMDD"},
        "end_date": {"type": "string", "description": "结束日期YYYYMMDD"},
        "adjust": {"type": "string", "default": "qfq", "enum": ["", "qfq", "hfq"]},
    }

    async def collect(self, params):
        import akshare as ak
        def _fetch():
            return ak.stock_zh_a_hist(
                symbol=params["symbol"],
                period="daily",
                start_date=params.get("start_date", "20200101"),
                end_date=params.get("end_date", pd.Timestamp.now().strftime("%Y%m%d")),
                adjust=params.get("adjust", "qfq"),
            )
        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df):
        field_map = AKSHARE_FIELD_MAPS.get("stock_zh_a_hist", {})
        df = raw_df.rename(columns=field_map)
        # Keep only standard columns
        schema = TABLE_SCHEMAS.get("stock_ohlcv", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df):
        v = BaseValidator()
        result = v.check_required_fields(df, ["symbol", "date", "close"])
        result.merge(v.check_no_negatives(df, ["volume"]))
        if all(c in df.columns for c in ["open", "high", "low", "close"]):
            result.merge(v.check_ohlc_logic(df))
        return result
```

Apply the same pattern for:
- `FundamentalsIndCollector` → `stock_financial_analysis_indicator_em` → `stock_fundamentals`
- `BalanceSheetCollector` → `stock_balance_sheet_by_report_em` → `stock_balance_sheet`
- `CashflowCollector` → `stock_cash_flow_sheet_by_report_em` → `stock_cashflow`
- `IncomeStatementCollector` → `stock_profit_sheet_by_report_em` → `stock_income_statement`
- `NewsCollector` → `stock_news_em` → `stock_news`
- `InsiderCollector` → `stock_hold_management_detail_em` → `stock_insider_transactions`

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_existing_collectors.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/collectors/implementations/ tests/test_existing_collectors.py
git commit -m "feat(collectors): add 7 existing-data collectors"
```

---

### Task 6: New 9 Collectors (A-share specific data)

**Files:**
- Create: `tradingagents/collectors/implementations/lhb.py`
- Create: `tradingagents/collectors/implementations/margin_sse.py`
- Create: `tradingagents/collectors/implementations/margin_szse.py`
- Create: `tradingagents/collectors/implementations/northbound.py`
- Create: `tradingagents/collectors/implementations/block_trade.py`
- Create: `tradingagents/collectors/implementations/pledge.py`
- Create: `tradingagents/collectors/implementations/institutional.py`
- Create: `tradingagents/collectors/implementations/sector.py`
- Create: `tradingagents/collectors/implementations/dividend.py`
- Create: `tradingagents/collectors/implementations/weibo.py`
- Test: `tests/test_new_collectors.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_new_collectors.py
"""Test new A-share specific collector implementations."""
import pytest
from tradingagents.collectors.implementations.lhb import LHBCollector
from tradingagents.collectors.implementations.margin_sse import MarginSSECollector
from tradingagents.collectors.implementations.margin_szse import MarginSZSECollector
from tradingagents.collectors.implementations.northbound import NorthboundCollector
from tradingagents.collectors.implementations.block_trade import BlockTradeCollector
from tradingagents.collectors.implementations.pledge import PledgeCollector
from tradingagents.collectors.implementations.institutional import InstitutionalCollector
from tradingagents.collectors.implementations.sector import SectorCollector
from tradingagents.collectors.implementations.dividend import DividendCollector
from tradingagents.collectors.implementations.weibo import WeiboCollector


ALL_NEW = [
    LHBCollector, MarginSSECollector, MarginSZSECollector, NorthboundCollector,
    BlockTradeCollector, PledgeCollector, InstitutionalCollector,
    SectorCollector, DividendCollector, WeiboCollector,
]


class TestNewCollectors:
    @pytest.mark.parametrize("cls", ALL_NEW)
    def test_has_required_attrs(self, cls):
        c = cls()
        assert hasattr(c, "name")
        assert hasattr(c, "target_table")
        assert hasattr(c, "params_schema")
        assert callable(getattr(c, "collect", None))
        assert callable(getattr(c, "map_fields", None))

    def test_lhb_config(self):
        c = LHBCollector()
        assert c.name == "stock_lhb_detail_em"
        assert c.target_table == "stock_lhb"

    def test_margin_sse_config(self):
        c = MarginSSECollector()
        assert c.name == "stock_margin_sse"
        assert c.target_table == "stock_margin"

    def test_northbound_config(self):
        c = NorthboundCollector()
        assert c.target_table == "stock_northbound"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_new_collectors.py -v`
Expected: FAIL

- [ ] **Step 3: Implement 10 new collector files**

Each follows the same pattern as Task 5. Key AKShare API mappings:

| Collector | AKShare API | Target Table | Key Params |
|-----------|------------|--------------|------------|
| LHBCollector | `stock_lhb_detail_em` | stock_lhb | start_date, end_date |
| MarginSSECollector | `stock_margin_sse` | stock_margin | start_date, end_date |
| MarginSZSECollector | `stock_margin_szse` | stock_margin | date |
| NorthboundCollector | `stock_hsgt_hist_em` | stock_northbound | symbol (default "北向资金") |
| BlockTradeCollector | `stock_dzjy_mrmx` | stock_block_trade | symbol (default "A股"), start_date, end_date |
| PledgeCollector | `stock_gpzy_pledge_ratio_em` | stock_pledge | date |
| InstitutionalCollector | `stock_institute_hold` | stock_institutional | symbol (quarter format) |
| SectorCollector | `stock_board_industry_name_em` | stock_sector | (no params) |
| DividendCollector | `stock_fhps_em` | stock_dividend | date |
| WeiboCollector | `stock_js_weibo_report` | stock_weibo_sentiment | time_period |

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_new_collectors.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/collectors/implementations/ tests/test_new_collectors.py
git commit -m "feat(collectors): add 10 A-share specific collectors"
```

---

### Task 7: SQLite Store (DB read layer for agents)

**Files:**
- Create: `tradingagents/dataflows/sqlite_store.py`
- Modify: `tradingagents/dataflows/interface.py`
- Test: `tests/test_sqlite_store.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_sqlite_store.py
"""Test SQLite vendor for agent data reads."""
import pytest
from tradingagents.dataflows.sqlite_store import SQLiteStore


class TestSQLiteStore:
    def test_has_all_methods(self):
        store = SQLiteStore()
        methods = [
            "get_stock_data", "get_indicators", "get_fundamentals",
            "get_balance_sheet", "get_cashflow", "get_income_statement",
            "get_news", "get_global_news", "get_insider_transactions",
        ]
        for m in methods:
            assert hasattr(store, m), f"Missing method: {m}"
            assert callable(getattr(store, m))

    def test_get_stock_data_empty_db(self):
        """When no data in DB, should raise DataNotFoundError."""
        store = SQLiteStore(db_url="sqlite:///:memory:")
        from tradingagents.dataflows.sqlite_store import DataNotFoundError
        with pytest.raises(DataNotFoundError):
            store.get_stock_data("600519", "2026-01-01", "2026-05-08")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_sqlite_store.py -v`
Expected: FAIL

- [ ] **Step 3: Implement sqlite_store.py**

```python
class DataNotFoundError(Exception):
    pass

class SQLiteStore:
    """Read collected data from SQLite for agent consumption."""
    
    def __init__(self, db_url=None):
        if db_url is None:
            from tradingagents.dataflows.config import get_config
            config = get_config()
            db_url = config.get("data_db_url", "sqlite:///web/data/tradingagents.db")
        self.engine = create_engine(db_url)
    
    def _query(self, table, where=None, order_by=None, limit=None) -> str:
        """Query a table and return CSV string."""
        # Build SQL, execute, format as CSV string
        # Return empty string if no data (caller handles)
        pass
    
    def get_stock_data(self, symbol, start_date, end_date) -> str:
        df = self._query_df("stock_ohlcv",
            where={"symbol": symbol, "date": [">=", start_date], "date2": ["<=", end_date]})
        if df.empty:
            raise DataNotFoundError(f"No OHLCV data for {symbol}")
        return df.to_csv(index=False)
    
    # ... 8 more methods following same pattern
```

- [ ] **Step 4: Modify interface.py**

Add SQLite vendor to the routing layer:

```python
from tradingagents.dataflows.sqlite_store import SQLiteStore, DataNotFoundError

_sqlite_store = SQLiteStore()

VENDOR_LIST = ["sqlite", "yfinance", "alpha_vantage", "akshare"]

VENDOR_METHODS = {
    "get_stock_data": {
        "sqlite": _sqlite_store.get_stock_data,
        "yfinance": get_YFin_data_online,
        # ... existing entries
    },
    # ... all 9 methods get sqlite entry
}
```

Update `route_to_vendor` to catch `DataNotFoundError` for fallback (same as rate limit errors).

Update `default_config.py`:
```python
"data_vendors": {
    "core_stock_apis": "sqlite",
    "technical_indicators": "sqlite",
    "fundamental_data": "sqlite",
    "news_data": "sqlite",
},
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pytest tests/test_sqlite_store.py -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add tradingagents/dataflows/sqlite_store.py tradingagents/dataflows/interface.py tradingagents/default_config.py tests/test_sqlite_store.py
git commit -m "feat(dataflows): add SQLite vendor for agent data reads"
```

---

### Task 8: Collector Service

**Files:**
- Create: `web/backend/services/collector_service.py`
- Test: `tests/test_collector_service.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_collector_service.py
"""Test collector service."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from web.backend.services.collector_service import CollectorService


class TestCollectorService:
    def test_list_collectors_empty(self):
        """Should return empty list when no collectors registered."""
        svc = CollectorService()
        # Mock DB session
        db = MagicMock()
        db.query.return_value.all.return_value = []
        result = svc.list_collectors(db)
        assert isinstance(result, list)

    def test_get_data_stats(self):
        db = MagicMock()
        svc = CollectorService()
        result = svc.get_data_stats(db)
        assert isinstance(result, dict)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_collector_service.py -v`
Expected: FAIL

- [ ] **Step 3: Implement collector_service.py**

```python
class CollectorService:
    def list_collectors(self, db: Session) -> list[dict]:
        """List all registered collectors with their status."""
        rows = db.query(CollectorRegistryModel).all()
        result = []
        for r in rows:
            last_log = db.query(CollectionLogModel)\
                .filter(CollectionLogModel.collector_id == r.id)\
                .order_by(CollectionLogModel.started_at.desc()).first()
            result.append({
                "name": r.name,
                "display_name": r.display_name,
                "category": r.category,
                "is_enabled": r.is_enabled,
                "last_sync": last_log.started_at if last_log else None,
                "last_status": last_log.status if last_log else None,
                "last_count": last_log.records_count if last_log else 0,
            })
        return result

    async def run_collector(self, db: Session, name: str, params: dict = None,
                           force: bool = False) -> dict:
        """Execute a single collector."""
        from tradingagents.collectors.registry import registry as collector_registry
        collector_cls = collector_registry.get(name)
        collector = collector_cls()
        
        effective_params = {**collector.get_default_params(), **(params or {})}
        
        # Create log entry
        log = CollectionLogModel(collector_id=..., status="running", params=effective_params)
        db.add(log)
        db.commit()
        
        try:
            if force:
                df = await collector.collect(effective_params)
            else:
                last_sync = self._get_last_sync(db, name)
                df = await collector.collect_incremental(effective_params, last_sync)
            
            df = collector.map_fields(df)
            validation = collector.validate(df)
            
            count = self._upsert(db, collector.target_table, df)
            
            log.status = "success" if validation.is_valid else "partial"
            log.records_count = count
            log.completed_at = datetime.utcnow()
            db.commit()
            return {"status": log.status, "count": count, "warnings": validation.warnings}
        except Exception as e:
            log.status = "failed"
            log.error_message = str(e)
            db.commit()
            raise

    async def run_all(self, db: Session, force: bool = False) -> list[dict]:
        """Run all enabled collectors."""
        pass

    def get_collection_logs(self, db: Session, collector_name: str = None,
                           limit: int = 50) -> list:
        pass

    def get_data_stats(self, db: Session) -> dict:
        """Return stats for each data table."""
        pass

    def _upsert(self, db: Session, table_name: str, df) -> int:
        """Insert or update rows. Returns count of rows affected."""
        pass
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_collector_service.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add web/backend/services/collector_service.py tests/test_collector_service.py
git commit -m "feat(web): add collector service layer"
```

---

### Task 9: API Endpoints

**Files:**
- Create: `web/backend/routers/collectors.py`
- Modify: `web/backend/schemas.py`
- Modify: `web/backend/main.py`
- Test: `tests/test_collector_api.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_collector_api.py
"""Test collector API endpoints."""
import pytest
from fastapi.testclient import TestClient
from web.backend.main import app
from web.backend.database import engine, Base, SessionLocal
from web.backend.models import User
from web.backend.auth import create_access_token
from passlib.hash import bcrypt

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def admin_token():
    db = SessionLocal()
    user = User(username="admin", email="admin@test.com",
                password_hash=bcrypt.hash("admin123"), role="admin", is_active=True)
    db.add(user)
    db.commit()
    token = create_access_token({"sub": user.username})
    db.close()
    return token


@pytest.fixture
def user_token():
    db = SessionLocal()
    user = User(username="user", email="user@test.com",
                password_hash=bcrypt.hash("test123"), role="user", is_active=True)
    db.add(user)
    db.commit()
    token = create_access_token({"sub": user.username})
    db.close()
    return token


class TestCollectorAPI:
    def test_list_collectors_requires_admin(self, user_token):
        r = client.get("/api/collectors",
                       headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 403

    def test_list_collectors_admin(self, admin_token):
        r = client.get("/api/collectors",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_run_collector_requires_admin(self, user_token):
        r = client.post("/api/collectors/test/run",
                        headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 403

    def test_get_logs(self, admin_token):
        r = client.get("/api/collectors/logs",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200

    def test_get_stats(self, admin_token):
        r = client.get("/api/collectors/stats",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_collector_api.py -v`
Expected: FAIL

- [ ] **Step 3: Add schemas to schemas.py**

Append to `web/backend/schemas.py`:

```python
class CollectorResponse(BaseModel):
    name: str
    display_name: str
    category: str
    is_enabled: bool
    last_sync: Optional[datetime] = None
    last_status: Optional[str] = None
    last_count: int = 0

class CollectionLogResponse(BaseModel):
    id: int
    collector_name: str
    status: str
    params: Optional[dict] = None
    records_count: int = 0
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None

class DataStatsResponse(BaseModel):
    tables: list[dict]
    total_records: int
    total_size_mb: float
```

- [ ] **Step 4: Create collectors router**

Create `web/backend/routers/collectors.py` with all 9 endpoints from the spec. Each endpoint requires admin via `require_admin` dependency.

- [ ] **Step 5: Register router in main.py**

```python
from web.backend.routers import collectors as collectors_router
app.include_router(collectors_router.router, prefix="/api/collectors", tags=["数据采集"])
```

- [ ] **Step 6: Run test to verify it passes**

Run: `python -m pytest tests/test_collector_api.py -v`
Expected: All PASS

- [ ] **Step 7: Commit**

```bash
git add web/backend/routers/collectors.py web/backend/schemas.py web/backend/main.py tests/test_collector_api.py
git commit -m "feat(web): add collector API endpoints"
```

---

### Task 10: Admin Frontend Page

**Files:**
- Create: `web/frontend/src/views/DataCollect.vue`
- Modify: `web/frontend/src/router/index.ts`

- [ ] **Step 1: Add route to router**

In `web/frontend/src/router/index.ts`, add under admin routes:

```typescript
{
  path: '/admin/collectors',
  name: 'DataCollect',
  component: () => import('../views/DataCollect.vue'),
  meta: { auth: true, admin: true },
},
```

- [ ] **Step 2: Implement DataCollect.vue**

Create the page with:
- Overview cards (total collectors, enabled, today's collections, data volume)
- Category tabs (全部, 行情数据, 基本面, 新闻, 特色数据, 情绪数据)
- Collector table (name, status badge, last sync, count, action buttons)
- Config dialog (dynamic form from `params_schema`)
- Collection log table at bottom
- "全部采集" button in header

Use existing patterns: `<script setup lang="ts">`, Element Plus components, dark theme inline styles, `api` from `../api`.

- [ ] **Step 3: Verify frontend builds**

Run: `cd web/frontend && npx vite build`
Expected: Build succeeds

- [ ] **Step 4: Commit**

```bash
git add web/frontend/src/views/DataCollect.vue web/frontend/src/router/index.ts
git commit -m "feat(web): add data collection admin page"
```

---

### Task 11: End-to-End Verification

- [ ] **Step 1: Run all tests**

Run: `python -m pytest tests/ -q --tb=short`
Expected: All PASS

- [ ] **Step 2: Build frontend**

Run: `cd web/frontend && npx vite build`
Expected: Build succeeds

- [ ] **Step 3: Verify backend imports**

Run: `python -c "from web.backend.main import app; print('OK')"`
Expected: OK

- [ ] **Step 4: Verify collector registry**

Run: `python -c "from tradingagents.collectors.registry import registry; print(len(registry.list_all()), 'collectors registered')"`
Expected: 18 collectors registered

- [ ] **Step 5: Verify SQLite vendor**

Run: `python -c "from tradingagents.dataflows.interface import VENDOR_LIST, VENDOR_METHODS; print(VENDOR_LIST); print(len(VENDOR_METHODS), 'methods')"`
Expected: sqlite is in VENDOR_LIST, 9 methods

---

## Dependency Graph

```
Task 1 (DB Models)
    └── Task 8 (Collector Service) ──┐
Task 2 (BaseCollector)                │
    └── Task 3 (Field Maps+Validators)│
         └── Task 4 (Registry) ───────┤
              ├── Task 5 (Existing 9) ┤
              └── Task 6 (New 9) ─────┤
                                       │
Task 7 (SQLite Store) ────────────────┤
                                       │
Task 9 (API Endpoints) ───────────────┘
    └── Task 10 (Frontend)
         └── Task 11 (E2E)
```

Tasks 1, 2, 3, 4 can be parallel. Tasks 5, 6 can be parallel. Task 7 is independent. Task 9 depends on 1+8. Task 10 depends on 9.
