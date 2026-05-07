"""Centralised prompt registry with DB-override and code-default fallback.

Usage
-----
At application startup, call::

    from web.backend.database import SessionLocal
    init_prompt_registry(SessionLocal)

Then anywhere in agent code::

    from tradingagents.agents.utils.prompt_registry import get_prompt

    prompt = get_prompt("market_analyst", "zh", user_id=42)

Resolution order (highest priority first):
1. User-specific override in DB (``user_id IS NOT NULL``)
2. Global default in DB (``user_id IS NULL``)
3. Hard-coded code default from :mod:`prompt_defaults`
"""

from __future__ import annotations

import contextlib
from typing import Callable, Generator, Optional

from sqlalchemy.orm import Session

from tradingagents.agents.utils.prompt_defaults import get_default_prompt

# ---------------------------------------------------------------------------
# Agent role keys recognised by the system
# ---------------------------------------------------------------------------

ALL_AGENT_KEYS: list[str] = [
    "market_analyst",
    "sentiment_analyst",
    "news_analyst",
    "fundamentals_analyst",
    "bull_researcher",
    "bear_researcher",
    "research_manager",
    "trader",
    "aggressive_debator",
    "conservative_debator",
    "neutral_debator",
    "portfolio_manager",
]

# ---------------------------------------------------------------------------
# PromptRegistry
# ---------------------------------------------------------------------------


class PromptRegistry:
    """Loads agent prompts from the database with fallback to code defaults."""

    def __init__(self) -> None:
        self._session_factory: Optional[Callable[[], Session]] = None

    # -- public API ---------------------------------------------------------

    def get_prompt(
        self,
        agent_key: str,
        language: str,
        user_id: int | None = None,
    ) -> str:
        """Return the prompt for *agent_key* in *language*.

        Resolution order:
        1. User-specific override (if *user_id* given)
        2. Global DB default (``user_id IS NULL``)
        3. Code-level default from :mod:`prompt_defaults`
        """
        lang = self._normalize_lang(language)

        # Try DB first (if configured)
        db_prompt = self._query_db(agent_key, lang, user_id)
        if db_prompt is not None:
            return db_prompt

        # Fall back to code default (raises KeyError on unknown key)
        return self._get_code_default(agent_key, lang)

    # -- internals ----------------------------------------------------------

    @staticmethod
    def _normalize_lang(language: str) -> str:
        """Normalise a language string to ``"zh"`` or ``"en"``.

        Chinese variants: ``"Chinese"``, ``"中文"``, ``"zh-cn"``,
        ``"zh_CN"``, ``"ZH"``, etc.  Everything else maps to ``"en"``.
        """
        lower = language.lower().replace("_", "-")
        if lower in ("zh", "zh-cn", "zh-tw", "chinese", "中文"):
            return "zh"
        return "en"

    def _query_db(
        self,
        agent_key: str,
        language: str,
        user_id: int | None,
    ) -> Optional[str]:
        """Query the ``AgentPrompt`` table.

        Returns the prompt content string, or ``None`` if no record is
        found **or** if the DB session factory has not been configured.
        """
        # Lazy import so the module works without the web backend installed
        try:
            from web.backend.models import AgentPrompt
        except ImportError:
            return None

        with self._db_session() as session:
            if session is None:
                return None

            # Priority: user-specific > global
            if user_id is not None:
                row = (
                    session.query(AgentPrompt)
                    .filter(
                        AgentPrompt.agent_key == agent_key,
                        AgentPrompt.language == language,
                        AgentPrompt.user_id == user_id,
                    )
                    .first()
                )
                if row is not None:
                    return row.prompt_content

            # Global default (user_id IS NULL)
            row = (
                session.query(AgentPrompt)
                .filter(
                    AgentPrompt.agent_key == agent_key,
                    AgentPrompt.language == language,
                    AgentPrompt.user_id.is_(None),
                )
                .first()
            )
            if row is not None:
                return row.prompt_content

        return None

    @staticmethod
    def _get_code_default(agent_key: str, language: str) -> str:
        """Return the hard-coded default prompt.

        Raises ``KeyError`` if *agent_key* is unknown.
        """
        return get_default_prompt(agent_key, language)

    @contextlib.contextmanager
    def _db_session(self) -> Generator[Session | None, None, None]:
        """Yield a database session, or ``None`` if no factory is configured.

        Used as a context manager so the session is always closed properly.
        """
        if self._session_factory is None:
            yield None
            return
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()


# ---------------------------------------------------------------------------
# Module-level singleton & convenience helpers
# ---------------------------------------------------------------------------

_registry = PromptRegistry()


def init_prompt_registry(session_factory: Callable[[], Session]) -> None:
    """Configure the global registry with a SQLAlchemy session factory.

    Call once at application startup::

        from web.backend.database import SessionLocal
        init_prompt_registry(SessionLocal)
    """
    _registry._session_factory = session_factory


def get_prompt(
    agent_key: str,
    language: str,
    user_id: int | None = None,
) -> str:
    """Convenience wrapper around :meth:`PromptRegistry.get_prompt`.

    Uses the module-level singleton :data:`_registry`.
    """
    return _registry.get_prompt(agent_key, language, user_id)
