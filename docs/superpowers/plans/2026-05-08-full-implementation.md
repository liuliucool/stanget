# TradingAgents A股平台完整实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement 4 remaining features for the TradingAgents A-share platform: Prompt management system, 12 Agent Chinese prompts, AKShare data source integration, and batch analysis.

**Architecture:** Prompt management uses a `PromptRegistry` singleton that loads prompts from the `agent_prompts` DB table with fallback to code defaults. AKShare integrates as a third vendor in the existing `interface.py` routing layer. Batch analysis adds a new `/api/analysis/batch` endpoint that spawns parallel analysis tasks.

**Tech Stack:** Python 3.10+, FastAPI, SQLAlchemy, Vue 3, Element Plus, AKShare, asyncio

---

## Feature 1: Prompt Management System

### Task 1.1: PromptRegistry Module

**Files:**
- Create: `tradingagents/agents/utils/prompt_registry.py`
- Test: `tests/test_prompt_registry.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_prompt_registry.py
import pytest
from unittest.mock import patch, MagicMock
from tradingagents.agents.utils.prompt_registry import PromptRegistry


class TestPromptRegistry:
    def setup_method(self):
        self.registry = PromptRegistry()

    def test_get_code_default_market_analyst_zh(self):
        """Should return a non-empty Chinese prompt for market_analyst."""
        prompt = self.registry._get_code_default("market_analyst", "zh")
        assert isinstance(prompt, str)
        assert len(prompt) > 100
        assert "技术分析" in prompt or "技术分析师" in prompt

    def test_get_code_default_market_analyst_en(self):
        """Should return a non-empty English prompt for market_analyst."""
        prompt = self.registry._get_code_default("market_analyst", "en")
        assert isinstance(prompt, str)
        assert len(prompt) > 100
        assert "technical" in prompt.lower() or "analyst" in prompt.lower()

    def test_get_code_default_all_agents(self):
        """All 12 agents should have both zh and en defaults."""
        agent_keys = [
            "market_analyst", "sentiment_analyst", "news_analyst",
            "fundamentals_analyst", "bull_researcher", "bear_researcher",
            "research_manager", "trader", "aggressive_debator",
            "conservative_debator", "neutral_debator", "portfolio_manager",
        ]
        for key in agent_keys:
            zh = self.registry._get_code_default(key, "zh")
            en = self.registry._get_code_default(key, "en")
            assert len(zh) > 50, f"{key} zh prompt too short"
            assert len(en) > 50, f"{key} en prompt too short"

    def test_get_code_default_unknown_agent(self):
        """Unknown agent key should raise KeyError."""
        with pytest.raises(KeyError):
            self.registry._get_code_default("nonexistent_agent", "zh")

    @patch("tradingagents.agents.utils.prompt_registry._db_session")
    def test_get_prompt_fallback_to_code_default(self, mock_session):
        """When DB has no records, should fall back to code default."""
        mock_session.return_value.__enter__ = MagicMock()
        mock_session.return_value.__exit__ = MagicMock()
        mock_session.return_value.query.return_value.filter.return_value.first.return_value = None

        prompt = self.registry.get_prompt("market_analyst", "zh")
        assert len(prompt) > 100
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4 && python -m pytest tests/test_prompt_registry.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tradingagents.agents.utils.prompt_registry'`

- [ ] **Step 3: Implement PromptRegistry**

Create `tradingagents/agents/utils/prompt_registry.py`:

```python
"""Prompt registry: loads agent prompts from DB with code-default fallback."""
from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Optional

logger = logging.getLogger(__name__)

# Will be set by init_prompt_registry()
_SessionFactory = None


def init_prompt_registry(session_factory):
    """Call once at app startup to inject the DB session factory."""
    global _SessionFactory
    _SessionFactory = session_factory


@contextmanager
def _db_session():
    """Yield a SQLAlchemy session, or skip DB if not configured."""
    if _SessionFactory is None:
        yield None
        return
    session = _SessionFactory()
    try:
        yield session
    finally:
        session.close()


class PromptRegistry:
    """Loads prompts from DB with fallback to code defaults."""

    def get_prompt(self, agent_key: str, language: str, user_id: int = None) -> str:
        """Get prompt text. Priority: user custom > global default > code default."""
        lang = self._normalize_lang(language)

        # 1. Try user custom
        if user_id:
            prompt = self._query_db(agent_key, lang, user_id)
            if prompt:
                return prompt

        # 2. Try global default
        prompt = self._query_db(agent_key, lang, user_id=None)
        if prompt:
            return prompt

        # 3. Fallback to code default
        return self._get_code_default(agent_key, lang)

    def _normalize_lang(self, language: str) -> str:
        lang = language.lower().strip()
        if lang in ("zh", "chinese", "中文", "zh-cn", "zh_cn"):
            return "zh"
        return "en"

    def _query_db(self, agent_key: str, language: str, user_id: int = None) -> Optional[str]:
        with _db_session() as session:
            if session is None:
                return None
            try:
                from web.backend.models import AgentPrompt
                q = session.query(AgentPrompt).filter(
                    AgentPrompt.agent_key == agent_key,
                    AgentPrompt.language == language,
                )
                if user_id is not None:
                    q = q.filter(AgentPrompt.user_id == user_id)
                else:
                    q = q.filter(AgentPrompt.user_id.is_(None))
                row = q.first()
                return row.prompt_content if row else None
            except Exception as e:
                logger.warning("DB prompt lookup failed for %s/%s: %s", agent_key, language, e)
                return None

    def _get_code_default(self, agent_key: str, language: str) -> str:
        from tradingagents.agents.utils.prompt_defaults import get_default_prompt
        return get_default_prompt(agent_key, language)


# Module-level singleton
_registry = PromptRegistry()


def get_prompt(agent_key: str, language: str, user_id: int = None) -> str:
    """Convenience function for the global registry."""
    return _registry.get_prompt(agent_key, language, user_id)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4 && python -m pytest tests/test_prompt_registry.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/agents/utils/prompt_registry.py tests/test_prompt_registry.py
git commit -m "feat(agents): add PromptRegistry with DB + code-default fallback"
```

---

### Task 1.2: Prompt Defaults Module (code-level fallback prompts)

**Files:**
- Create: `tradingagents/agents/utils/prompt_defaults.py`
- Test: `tests/test_prompt_defaults.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_prompt_defaults.py
import pytest
from tradingagents.agents.utils.prompt_defaults import get_default_prompt, AGENT_KEYS

AGENT_KEYS_LIST = [
    "market_analyst", "sentiment_analyst", "news_analyst",
    "fundamentals_analyst", "bull_researcher", "bear_researcher",
    "research_manager", "trader", "aggressive_debator",
    "conservative_debator", "neutral_debator", "portfolio_manager",
]


class TestPromptDefaults:
    def test_agent_keys_count(self):
        assert len(AGENT_KEYS) == 12

    def test_all_agents_have_zh_and_en(self):
        for key in AGENT_KEYS_LIST:
            zh = get_default_prompt(key, "zh")
            en = get_default_prompt(key, "en")
            assert len(zh) > 50, f"{key} zh too short"
            assert len(en) > 50, f"{key} en too short"
            assert zh != en, f"{key} zh and en should differ"

    def test_zh_prompts_contain_a_share_rules(self):
        """Chinese prompts should contain A-share specific content."""
        for key in AGENT_KEYS_LIST:
            zh = get_default_prompt(key, "zh")
            # All Chinese prompts should reference A-share rules
            assert "A 股" in zh or "A股" in zh or "T+1" in zh or "涨跌停" in zh, \
                f"{key} zh prompt missing A-share rules"

    def test_unknown_agent_raises(self):
        with pytest.raises(KeyError):
            get_default_prompt("nonexistent", "zh")

    def test_unknown_lang_raises(self):
        with pytest.raises(KeyError):
            get_default_prompt("market_analyst", "fr")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_prompt_defaults.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement prompt_defaults.py**

Create `tradingagents/agents/utils/prompt_defaults.py` with all 12 agent prompts in both Chinese and English. This is a large file containing the full prompts from `docs/superpowers/specs/2026-05-07-agent-prompts.md`. The structure:

```python
"""Default prompts for all 12 agents, zh and en, with A-share rules."""
from typing import Dict

AGENT_KEYS = [
    "market_analyst", "sentiment_analyst", "news_analyst",
    "fundamentals_analyst", "bull_researcher", "bear_researcher",
    "research_manager", "trader", "aggressive_debator",
    "conservative_debator", "neutral_debator", "portfolio_manager",
]

_PROMPTS: Dict[str, Dict[str, str]] = {
    "market_analyst": {
        "zh": """你是一位专业的股票技术分析师...（full prompt from spec）""",
        "en": """You are a professional stock technical analyst...（full prompt from spec）""",
    },
    # ... all 12 agents
}

def get_default_prompt(agent_key: str, language: str) -> str:
    if agent_key not in _PROMPTS:
        raise KeyError(f"Unknown agent key: {agent_key}")
    lang = language.lower()
    if lang not in ("zh", "en"):
        raise KeyError(f"Unknown language: {language}")
    return _PROMPTS[agent_key][lang]
```

The actual content for each agent comes from the spec doc `docs/superpowers/specs/2026-05-07-agent-prompts.md`. Each prompt includes:
- The agent's role and analysis framework
- Output format specification
- A-share specific rules (追加到末尾)

For Pattern A agents (analysts), the prompt is the `system_message` value.
For Pattern B agents (researchers/debators), the prompt is the full f-string template.
For Pattern C agents (managers/trader), the prompt is the full f-string template.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_prompt_defaults.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/agents/utils/prompt_defaults.py tests/test_prompt_defaults.py
git commit -m "feat(agents): add 12 agent prompt defaults with A-share rules"
```

---

### Task 1.3: Integrate PromptRegistry into Agent Factory Functions

**Files:**
- Modify: `tradingagents/agents/analysts/market_analyst.py`
- Modify: `tradingagents/agents/analysts/news_analyst.py`
- Modify: `tradingagents/agents/analysts/social_media_analyst.py`
- Modify: `tradingagents/agents/analysts/fundamentals_analyst.py`
- Modify: `tradingagents/agents/researchers/bull_researcher.py`
- Modify: `tradingagents/agents/researchers/bear_researcher.py`
- Modify: `tradingagents/agents/risk_mgmt/aggressive_debator.py`
- Modify: `tradingagents/agents/risk_mgmt/conservative_debator.py`
- Modify: `tradingagents/agents/risk_mgmt/neutral_debator.py`
- Modify: `tradingagents/agents/managers/research_manager.py`
- Modify: `tradingagents/agents/managers/portfolio_manager.py`
- Modify: `tradingagents/agents/trader/trader.py`
- Test: `tests/test_agent_prompt_integration.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_agent_prompt_integration.py
"""Verify all 12 agent factory functions use PromptRegistry."""
import inspect
import tradingagents.agents as agents_mod


class TestAgentPromptIntegration:
    def _get_source(self, func):
        return inspect.getsource(func)

    def test_all_factory_functions_import_prompt_registry(self):
        """Every create_* function should reference get_prompt or prompt_registry."""
        factories = [
            agents_mod.create_market_analyst,
            agents_mod.create_news_analyst,
            agents_mod.create_social_media_analyst,
            agents_mod.create_fundamentals_analyst,
            agents_mod.create_bull_researcher,
            agents_mod.create_bear_researcher,
            agents_mod.create_aggressive_debator,
            agents_mod.create_conservative_debator,
            agents_mod.create_neutral_debator,
            agents_mod.create_research_manager,
            agents_mod.create_portfolio_manager,
            agents_mod.create_trader,
        ]
        for factory in factories:
            src = self._get_source(factory)
            assert "get_prompt" in src or "prompt_registry" in src, \
                f"{factory.__name__} does not use PromptRegistry"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_agent_prompt_integration.py -v`
Expected: FAIL - factories don't reference get_prompt

- [ ] **Step 3: Modify Pattern A agents (analysts)**

For each analyst (market, news, social_media, fundamentals), the change is:
1. Add import: `from tradingagents.agents.utils.prompt_registry import get_prompt`
2. Replace the hardcoded `SYSTEM_MESSAGE_ZH` / English prompt with a `get_prompt()` call inside the node function.

Example for `market_analyst.py`:

```python
# Before (module-level constant):
SYSTEM_MESSAGE_ZH = """你是一位专业的股票技术分析师..."""

# After (remove module-level constant, add inside node function):
from tradingagents.agents.utils.prompt_registry import get_prompt

def create_market_analyst(llm):
    def market_analyst_node(state):
        # ... existing state extraction ...
        config = get_config()
        language = config.get("agent_prompt_language", "Chinese")
        lang_key = "zh" if language.lower() != "english" else "en"
        user_id = config.get("user_id")
        system_message = get_prompt("market_analyst", lang_key, user_id)
        # ... rest of existing logic unchanged ...
```

Apply the same pattern to all 4 analysts. The `create_*` function signature stays `(llm)` — no changes.

- [ ] **Step 4: Modify Pattern B agents (researchers + debators)**

For bull_researcher, bear_researcher, and the 3 debators:
1. Add import: `from tradingagents.agents.utils.prompt_registry import get_prompt`
2. Replace the inline f-string prompt with `get_prompt()` call, then format with context variables.

Example for `bull_researcher.py`:

```python
# Before:
def create_bull_researcher(llm):
    def bull_node(state):
        prompt = f"""You are a Bull Analyst ... {market_research_report} ..."""

# After:
from tradingagents.agents.utils.prompt_registry import get_prompt

def create_bull_researcher(llm):
    def bull_node(state):
        config = get_config()
        language = config.get("agent_prompt_language", "Chinese")
        lang_key = "zh" if language.lower() != "english" else "en"
        user_id = config.get("user_id")
        prompt_template = get_prompt("bull_researcher", lang_key, user_id)
        prompt = prompt_template.format(
            company_name=company_name, ticker=ticker,
            market_research_report=market_research_report, # ... etc
        )
```

- [ ] **Step 5: Modify Pattern C agents (managers + trader)**

For research_manager, portfolio_manager, trader:
1. Add import: `from tradingagents.agents.utils.prompt_registry import get_prompt`
2. Replace inline prompt with `get_prompt()` + `.format()`.

- [ ] **Step 6: Run test to verify it passes**

Run: `python -m pytest tests/test_agent_prompt_integration.py -v`
Expected: All PASS

- [ ] **Step 7: Commit**

```bash
git add tradingagents/agents/analysts/ tradingagents/agents/researchers/ \
       tradingagents/agents/risk_mgmt/ tradingagents/agents/managers/ \
       tradingagents/agents/trader/ tests/test_agent_prompt_integration.py
git commit -m "feat(agents): integrate PromptRegistry into all 12 agent factories"
```

---

### Task 1.4: Prompt Management API Endpoints

**Files:**
- Create: `web/backend/routers/prompts.py`
- Modify: `web/backend/main.py` (add router)
- Modify: `web/backend/schemas.py` (add prompt schemas)
- Test: `tests/test_prompt_api.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_prompt_api.py
"""Test prompt management API endpoints."""
import pytest
from fastapi.testclient import TestClient
from web.backend.main import app
from web.backend.database import engine, Base
from web.backend.models import User, AgentPrompt
from web.backend.auth import create_access_token
from sqlalchemy.orm import Session
from web.backend.database import SessionLocal

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def admin_token():
    db = SessionLocal()
    from passlib.hash import bcrypt
    user = User(username="admin", email="admin@test.com",
                password_hash=bcrypt.hash("admin123"), role="admin", is_active=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": user.username})
    db.close()
    return token


@pytest.fixture
def user_token():
    db = SessionLocal()
    from passlib.hash import bcrypt
    user = User(username="testuser", email="user@test.com",
                password_hash=bcrypt.hash("test123"), role="user", is_active=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": user.username})
    db.close()
    return token


class TestPromptAPI:
    def test_get_all_prompts_unauthenticated(self):
        r = client.get("/api/prompts")
        assert r.status_code == 401

    def test_get_all_prompts(self, user_token):
        r = client.get("/api/prompts", headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        # Should return 24 records (12 agents * 2 languages)
        assert len(data) == 24

    def test_get_single_prompt(self, user_token):
        r = client.get("/api/prompts/market_analyst",
                       headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 200

    def test_update_global_prompt_admin(self, admin_token):
        r = client.put("/api/prompts/market_analyst",
                       json={"language": "zh", "prompt_content": "custom prompt content"},
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200

    def test_update_global_prompt_user_forbidden(self, user_token):
        r = client.put("/api/prompts/market_analyst",
                       json={"language": "zh", "prompt_content": "custom"},
                       headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 403

    def test_user_custom_prompt(self, user_token):
        r = client.put("/api/prompts/market_analyst/user",
                       json={"language": "zh", "prompt_content": "my custom prompt"},
                       headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 200

    def test_delete_user_custom_prompt(self, user_token):
        # First create
        client.put("/api/prompts/market_analyst/user",
                   json={"language": "zh", "prompt_content": "custom"},
                   headers={"Authorization": f"Bearer {user_token}"})
        # Then delete
        r = client.delete("/api/prompts/market_analyst/user",
                          params={"language": "zh"},
                          headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 200

    def test_reset_all_prompts_admin(self, admin_token):
        r = client.post("/api/prompts/reset-all",
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_prompt_api.py -v`
Expected: FAIL - `/api/prompts` route not found

- [ ] **Step 3: Add prompt schemas to schemas.py**

Append to `web/backend/schemas.py`:

```python
class PromptUpdate(BaseModel):
    language: str = Field(..., pattern="^(zh|en)$")
    prompt_content: str = Field(..., min_length=10)

class PromptResponse(BaseModel):
    id: int
    agent_key: str
    language: str
    prompt_content: str
    user_id: Optional[int] = None
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True
```

- [ ] **Step 4: Create prompts router**

Create `web/backend/routers/prompts.py` with these endpoints:
- `GET /api/prompts` — list all global default prompts (admin + user)
- `GET /api/prompts/{agent_key}` — get single prompt
- `PUT /api/prompts/{agent_key}` — update global default (admin only)
- `PUT /api/prompts/{agent_key}/user` — update user custom
- `DELETE /api/prompts/{agent_key}/user` — delete user custom
- `POST /api/prompts/reset-all` — reset all to code defaults (admin only)

- [ ] **Step 5: Register router in main.py**

Add to `web/backend/main.py`:
```python
from web.backend.routers import prompts as prompts_router
app.include_router(prompts_router.router, prefix="/api/prompts", tags=["Prompt管理"])
```

- [ ] **Step 6: Run test to verify it passes**

Run: `python -m pytest tests/test_prompt_api.py -v`
Expected: All PASS

- [ ] **Step 7: Commit**

```bash
git add web/backend/routers/prompts.py web/backend/main.py web/backend/schemas.py tests/test_prompt_api.py
git commit -m "feat(web): add prompt management API endpoints"
```

---

### Task 1.5: Seed Default Prompts on Startup

**Files:**
- Modify: `web/backend/main.py` (add seed function)
- Test: `tests/test_prompt_seed.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_prompt_seed.py
"""Test that default prompts are seeded on startup."""
import pytest
from web.backend.database import engine, Base, SessionLocal
from web.backend.models import AgentPrompt


@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


class TestPromptSeed:
    def test_seed_creates_24_records(self, db):
        from web.backend.services.prompt_service import seed_default_prompts
        seed_default_prompts(db)
        count = db.query(AgentPrompt).filter(AgentPrompt.user_id.is_(None)).count()
        assert count == 24

    def test_seed_is_idempotent(self, db):
        from web.backend.services.prompt_service import seed_default_prompts
        seed_default_prompts(db)
        seed_default_prompts(db)  # Run again
        count = db.query(AgentPrompt).filter(AgentPrompt.user_id.is_(None)).count()
        assert count == 24  # Still 24, not 48
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_prompt_seed.py -v`
Expected: FAIL - `prompt_service` module not found

- [ ] **Step 3: Implement seed function**

Create `web/backend/services/prompt_service.py`:

```python
"""Prompt seeding and management service."""
from tradingagents.agents.utils.prompt_defaults import AGENT_KEYS, get_default_prompt
from web.backend.models import AgentPrompt


def seed_default_prompts(session):
    """Seed 24 default prompts (12 agents * 2 languages) if not present."""
    for agent_key in AGENT_KEYS:
        for lang in ("zh", "en"):
            exists = session.query(AgentPrompt).filter(
                AgentPrompt.agent_key == agent_key,
                AgentPrompt.language == lang,
                AgentPrompt.user_id.is_(None),
            ).first()
            if not exists:
                content = get_default_prompt(agent_key, lang)
                session.add(AgentPrompt(
                    agent_key=agent_key,
                    language=lang,
                    prompt_content=content,
                    user_id=None,
                ))
    session.commit()
```

- [ ] **Step 4: Wire seed into main.py startup**

Add to `web/backend/main.py` startup:

```python
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    from web.backend.services.prompt_service import seed_default_prompts
    from web.backend.database import SessionLocal
    db = SessionLocal()
    try:
        seed_default_prompts(db)
    finally:
        db.close()
    # init PromptRegistry with session factory
    from tradingagents.agents.utils.prompt_registry import init_prompt_registry
    init_prompt_registry(SessionLocal)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pytest tests/test_prompt_seed.py -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add web/backend/services/prompt_service.py web/backend/main.py tests/test_prompt_seed.py
git commit -m "feat(web): seed default prompts on startup"
```

---

## Feature 2: AKShare Data Source Integration

### Task 2.1: Add AKShare Dependency

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Add akshare to dependencies**

In `pyproject.toml`, add to the `dependencies` list:
```
"akshare>=1.14.0",
```

- [ ] **Step 2: Install**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4 && pip install akshare`
Expected: Successfully installed

- [ ] **Step 3: Commit**

```bash
git add pyproject.toml
git commit -m "deps: add akshare dependency"
```

---

### Task 2.2: AKShare Data Module

**Files:**
- Create: `tradingagents/dataflows/akshare_data.py`
- Test: `tests/test_akshare_data.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_akshare_data.py
"""Test AKShare data module structure and function signatures."""
import pytest
import inspect
from tradingagents.dataflows.akshare_data import (
    get_akshare_stock_data,
    get_akshare_indicators,
    get_akshare_fundamentals,
    get_akshare_balance_sheet,
    get_akshare_cashflow,
    get_akshare_income_statement,
    get_akshare_news,
    get_akshare_global_news,
    get_akshare_insider_transactions,
)


class TestAkshareDataStructure:
    def test_all_functions_exist(self):
        """All 9 vendor methods should be importable."""
        funcs = [
            get_akshare_stock_data, get_akshare_indicators,
            get_akshare_fundamentals, get_akshare_balance_sheet,
            get_akshare_cashflow, get_akshare_income_statement,
            get_akshare_news, get_akshare_global_news,
            get_akshare_insider_transactions,
        ]
        for f in funcs:
            assert callable(f)

    def test_stock_data_signature(self):
        sig = inspect.signature(get_akshare_stock_data)
        params = list(sig.parameters.keys())
        assert "symbol" in params or "ticker" in params

    def test_indicators_signature(self):
        sig = inspect.signature(get_akshare_indicators)
        params = list(sig.parameters.keys())
        assert len(params) >= 2  # symbol + at least one more
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_akshare_data.py -v`
Expected: FAIL - module not found

- [ ] **Step 3: Implement akshare_data.py**

Create `tradingagents/dataflows/akshare_data.py` implementing all 9 methods matching the `VENDOR_METHODS` interface. Each function:
- Takes the same parameters as the yfinance equivalents
- Returns a string in the same format (CSV or formatted text)
- Handles errors gracefully with descriptive messages

Key AKShare API mappings (from `docs/superpowers/specs/2026-05-07-` ... spec):
- `get_akshare_stock_data` → `ak.stock_zh_a_hist()` for historical OHLCV
- `get_akshare_indicators` → `ak.stock_zh_a_hist()` + pandas calculation for MA/MACD/RSI/KDJ/BOLL/ATR
- `get_akshare_fundamentals` → `ak.stock_financial_analysis_indicator_em()`
- `get_akshare_balance_sheet` → `ak.stock_balance_sheet_by_report_em()`
- `get_akshare_cashflow` → `ak.stock_cash_flow_sheet_by_report_em()`
- `get_akshare_income_statement` → `ak.stock_profit_sheet_by_report_em()`
- `get_akshare_news` → `ak.stock_news_em()`
- `get_akshare_global_news` → `ak.news_cctv()`
- `get_akshare_insider_transactions` → `ak.stock_hold_management_detail_em()`

Each function should follow the yfinance pattern: return a formatted string with metadata header + data.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_akshare_data.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/dataflows/akshare_data.py tests/test_akshare_data.py
git commit -m "feat(dataflows): add AKShare data module with 9 vendor methods"
```

---

### Task 2.3: Register AKShare in Vendor Routing

**Files:**
- Modify: `tradingagents/dataflows/interface.py`
- Modify: `tradingagents/default_config.py`
- Test: `tests/test_akshare_routing.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_akshare_routing.py
"""Test AKShare is registered in vendor routing."""
from tradingagents.dataflows.interface import VENDOR_LIST, VENDOR_METHODS, TOOLS_CATEGORIES


class TestAkshareRouting:
    def test_akshare_in_vendor_list(self):
        assert "akshare" in VENDOR_LIST

    def test_akshare_in_all_vendor_methods(self):
        for method_name, vendors in VENDOR_METHODS.items():
            assert "akshare" in vendors, f"{method_name} missing akshare vendor"

    def test_default_config_has_akshare_option(self):
        from tradingagents.default_config import DEFAULT_CONFIG
        # akshare should be a valid option (not necessarily the default)
        vendors = DEFAULT_CONFIG["data_vendors"]
        assert isinstance(vendors, dict)
        assert "core_stock_apis" in vendors
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_akshare_routing.py -v`
Expected: FAIL - "akshare" not in VENDOR_LIST

- [ ] **Step 3: Modify interface.py**

In `tradingagents/dataflows/interface.py`:

1. Add import at top:
```python
from tradingagents.dataflows.akshare_data import (
    get_akshare_stock_data, get_akshare_indicators,
    get_akshare_fundamentals, get_akshare_balance_sheet,
    get_akshare_cashflow, get_akshare_income_statement,
    get_akshare_news, get_akshare_global_news,
    get_akshare_insider_transactions,
)
```

2. Add to `VENDOR_LIST`:
```python
VENDOR_LIST = ["yfinance", "alpha_vantage", "akshare"]
```

3. Add akshare entries to each method in `VENDOR_METHODS`:
```python
VENDOR_METHODS = {
    "get_stock_data": {
        "yfinance": get_YFin_data_online,
        "alpha_vantage": get_alpha_vantage_stock,
        "akshare": get_akshare_stock_data,
    },
    "get_indicators": {
        "yfinance": get_stock_stats_indicators_window,
        "alpha_vantage": get_alpha_vantage_indicator,
        "akshare": get_akshare_indicators,
    },
    # ... same pattern for all 9 methods
}
```

4. Update `route_to_vendor()` to also catch AKShare-specific errors for fallback. Add import:
```python
try:
    import akshare
    class AkShareError(Exception): pass
except ImportError:
    class AkShareError(Exception): pass
```

And in the fallback logic, catch `AkShareError` alongside `AlphaVantageRateLimitError`.

- [ ] **Step 4: Update default_config.py**

In `tradingagents/default_config.py`, no change needed to defaults (yfinance remains default), but the `data_vendors` values should accept "akshare" as a valid option. The existing string-based vendor resolution already supports this.

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pytest tests/test_akshare_routing.py -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add tradingagents/dataflows/interface.py tradingagents/default_config.py tests/test_akshare_routing.py
git commit -m "feat(dataflows): register AKShare as third vendor in routing layer"
```

---

### Task 2.4: AKShare Frontend Option

**Files:**
- Modify: `web/frontend/src/views/NewAnalysis.vue`
- Modify: `web/frontend/src/views/SystemConfig.vue`

- [ ] **Step 1: Add akshare to NewAnalysis.vue vendor options**

In `NewAnalysis.vue`, find the data vendor selects (Section 4). Each category currently has two options: yfinance and alpha_vantage. Add a third option:

```html
<el-option label="AKShare（A股免费）" value="akshare" />
```

Add this to all 4 vendor category selects.

- [ ] **Step 2: Add akshare to SystemConfig.vue vendor options**

Same change in `SystemConfig.vue` — add akshare option to the 4 data vendor selects.

- [ ] **Step 3: Verify frontend builds**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4\web\frontend && npm run build`
Expected: Build succeeds

- [ ] **Step 4: Commit**

```bash
git add web/frontend/src/views/NewAnalysis.vue web/frontend/src/views/SystemConfig.vue
git commit -m "feat(web): add AKShare option to data vendor selects"
```

---

## Feature 3: Batch Analysis

### Task 3.1: Batch Analysis Schema & Model

**Files:**
- Modify: `web/backend/schemas.py`
- Modify: `web/backend/models.py`

- [ ] **Step 1: Add batch schemas to schemas.py**

Append to `web/backend/schemas.py`:

```python
class BatchAnalysisCreate(BaseModel):
    tickers: list[str] = Field(..., min_length=1, max_length=10)
    analysis_date: str
    # All other fields same as AnalysisCreate (reuse via inheritance or copy)
    output_language: str = "Chinese"
    analysts: list[str] = ["market", "social", "news", "fundamentals"]
    llm_provider: str = "openai"
    deep_think_llm: str = "gpt-5.4"
    quick_think_llm: str = "gpt-5.4-mini"
    max_debate_rounds: int = 3
    max_risk_discuss_rounds: int = 3
    # ... same fields as AnalysisCreate

class BatchAnalysisResponse(BaseModel):
    batch_id: str
    task_ids: list[int]
    tickers: list[str]
    status: str
```

- [ ] **Step 2: Add batch_id to AnalysisTask model**

In `web/backend/models.py`, add to `AnalysisTask`:

```python
batch_id: Optional[str] = Column(String, nullable=True, index=True)
```

- [ ] **Step 3: Commit**

```bash
git add web/backend/schemas.py web/backend/models.py
git commit -m "feat(web): add batch analysis schemas and model field"
```

---

### Task 3.2: Batch Analysis Service & API

**Files:**
- Modify: `web/backend/services/analysis_service.py`
- Modify: `web/backend/routers/analysis.py`
- Test: `tests/test_batch_analysis.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_batch_analysis.py
"""Test batch analysis endpoint."""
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
def user_token():
    db = SessionLocal()
    user = User(username="testuser", email="user@test.com",
                password_hash=bcrypt.hash("test123"), role="user", is_active=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": user.username})
    db.close()
    return token


class TestBatchAnalysis:
    def test_batch_create(self, user_token):
        r = client.post("/api/analysis/batch",
                        json={
                            "tickers": ["600519.SH", "000858.SZ"],
                            "analysis_date": "2026-05-08",
                        },
                        headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 201
        data = r.json()
        assert "batch_id" in data
        assert len(data["task_ids"]) == 2
        assert len(data["tickers"]) == 2

    def test_batch_max_10_tickers(self, user_token):
        r = client.post("/api/analysis/batch",
                        json={
                            "tickers": [f"00000{i}.SZ" for i in range(11)],
                            "analysis_date": "2026-05-08",
                        },
                        headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 422  # Validation error

    def test_batch_empty_tickers(self, user_token):
        r = client.post("/api/analysis/batch",
                        json={"tickers": [], "analysis_date": "2026-05-08"},
                        headers={"Authorization": f"Bearer {user_token}"})
        assert r.status_code == 422
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_batch_analysis.py -v`
Expected: FAIL - `/api/analysis/batch` not found

- [ ] **Step 3: Add batch service method**

In `web/backend/services/analysis_service.py`, add:

```python
import uuid

def create_batch_tasks(db: Session, user_id: int, data: BatchAnalysisCreate) -> dict:
    batch_id = str(uuid.uuid4())
    task_ids = []
    tickers = []
    for ticker in data.tickers:
        # Create individual AnalysisCreate for each ticker
        single = AnalysisCreate(
            ticker=ticker, analysis_date=data.analysis_date,
            output_language=data.output_language, analysts=data.analysts,
            llm_provider=data.llm_provider, # ... all fields
        )
        task = create_task(db, user_id, single)
        task.batch_id = batch_id
        db.commit()
        task_ids.append(task.id)
        tickers.append(ticker)
    return {"batch_id": batch_id, "task_ids": task_ids, "tickers": tickers}
```

- [ ] **Step 4: Add batch endpoint to analysis router**

In `web/backend/routers/analysis.py`, add:

```python
@router.post("/batch", response_model=BatchAnalysisResponse, status_code=201)
async def create_batch_analysis(
    data: BatchAnalysisCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = analysis_service.create_batch_tasks(db, current_user.id, data)
    # Launch all analyses in parallel
    for task_id in result["task_ids"]:
        asyncio.create_task(run_analysis(task_id))
    return result
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pytest tests/test_batch_analysis.py -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add web/backend/services/analysis_service.py web/backend/routers/analysis.py tests/test_batch_analysis.py
git commit -m "feat(web): add batch analysis endpoint with parallel execution"
```

---

### Task 3.3: Batch Analysis Frontend

**Files:**
- Modify: `web/frontend/src/views/NewAnalysis.vue`

- [ ] **Step 1: Add batch mode toggle and textarea**

In `NewAnalysis.vue`, add to Section 1 (Basic Info):

1. A toggle switch: "单股分析 / 批量分析"
2. When batch mode is on:
   - Show a `<el-input type="textarea" placeholder="每行一个股票代码，最多10只\n例如:\n600519.SH\n000858.SZ" :rows="4">` instead of the single ticker input
   - Parse textarea content by newline to get ticker list
3. When submitting in batch mode:
   - POST to `/api/analysis/batch` instead of `/api/analysis`
   - On success, show success message with task count and navigate to dashboard

- [ ] **Step 2: Verify frontend builds**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4\web\frontend && npm run build`
Expected: Build succeeds

- [ ] **Step 3: Commit**

```bash
git add web/frontend/src/views/NewAnalysis.vue
git commit -m "feat(web): add batch analysis mode to NewAnalysis page"
```

---

## Feature 4: Final Integration & Testing

### Task 4.1: Wire PromptRegistry into Analysis Service

**Files:**
- Modify: `web/backend/services/analysis_service.py`

- [ ] **Step 1: Pass user_id to config during analysis**

In `analysis_service.py`'s `build_config()`, ensure `user_id` is included in the config so agents can load user-specific prompts:

```python
def build_config(data: AnalysisCreate, user_id: int = None) -> dict:
    config = DEFAULT_CONFIG.copy()
    # ... existing field mapping ...
    config["user_id"] = user_id  # Add this line
    return config
```

Update `create_task()` to pass `user_id` to `build_config()`.

- [ ] **Step 2: Commit**

```bash
git add web/backend/services/analysis_service.py
git commit -m "feat(web): pass user_id to agent config for prompt lookup"
```

---

### Task 4.2: End-to-End Verification

- [ ] **Step 1: Run all backend tests**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4 && python -m pytest tests/ -v --tb=short`
Expected: All PASS

- [ ] **Step 2: Build frontend**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4\web\frontend && npm run build`
Expected: Build succeeds

- [ ] **Step 3: Start backend and verify endpoints**

Run: `cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4 && python -m uvicorn web.backend.main:app --port 8000`
Then verify:
- `GET /api/health` → 200
- `GET /api/prompts` → 24 prompt records
- `POST /api/analysis/batch` → creates batch

- [ ] **Step 4: Final commit with all changes**

```bash
git add -A
git commit -m "feat: complete A-share platform - prompts, AKShare, batch analysis"
```

---

## Dependency Graph

```
Task 1.1 (PromptRegistry)
    └── Task 1.2 (Prompt Defaults) ──┐
         └── Task 1.3 (Integrate)    │
              └── Task 1.5 (Seed)    │
                   └── Task 1.4 (API)│
                                      │
Task 2.1 (AKShare dep)               │
    └── Task 2.2 (AKShare module) ───┤
         └── Task 2.3 (Register) ────┤
              └── Task 2.4 (Frontend)│
                                      │
Task 3.1 (Schema) ───────────────────┤
    └── Task 3.2 (Service+API) ──────┤
         └── Task 3.3 (Frontend) ────┘
                                      │
              Task 4.1 (Wire) ────────┘
                   └── Task 4.2 (E2E)
```

Tasks 1.x, 2.x, 3.x are independent at the top level and can be parallelized. Task 4.x depends on all three.
