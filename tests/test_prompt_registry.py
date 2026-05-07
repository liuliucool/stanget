"""Tests for tradingagents.agents.utils.prompt_registry."""

import pytest
from unittest.mock import MagicMock, patch

from tradingagents.agents.utils.prompt_registry import (
    PromptRegistry,
    get_prompt,
    init_prompt_registry,
    _registry,
    ALL_AGENT_KEYS,
)


class TestNormalizeLang:
    def test_chinese_variants(self):
        reg = PromptRegistry()
        assert reg._normalize_lang("Chinese") == "zh"
        assert reg._normalize_lang("中文") == "zh"
        assert reg._normalize_lang("zh-cn") == "zh"
        assert reg._normalize_lang("zh_CN") == "zh"
        assert reg._normalize_lang("ZH") == "zh"

    def test_english_variants(self):
        reg = PromptRegistry()
        assert reg._normalize_lang("English") == "en"
        assert reg._normalize_lang("en") == "en"
        assert reg._normalize_lang("EN") == "en"
        assert reg._normalize_lang("fr") == "en"
        assert reg._normalize_lang("ja") == "en"


class TestGetCodeDefault:
    @pytest.mark.parametrize("agent_key", ALL_AGENT_KEYS)
    def test_zh_returns_non_empty(self, agent_key):
        reg = PromptRegistry()
        result = reg._get_code_default(agent_key, "zh")
        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.parametrize("agent_key", ALL_AGENT_KEYS)
    def test_en_returns_non_empty(self, agent_key):
        reg = PromptRegistry()
        result = reg._get_code_default(agent_key, "en")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_unknown_agent_raises_key_error(self):
        reg = PromptRegistry()
        with pytest.raises(KeyError):
            reg._get_code_default("nonexistent_agent", "en")

    def test_unknown_agent_zh_raises_key_error(self):
        reg = PromptRegistry()
        with pytest.raises(KeyError):
            reg._get_code_default("nonexistent_agent", "zh")


class TestQueryDb:
    def test_returns_none_when_no_factory(self):
        reg = PromptRegistry()
        result = reg._query_db("market_analyst", "en", None)
        assert result is None

    def test_returns_prompt_from_db(self):
        reg = PromptRegistry()
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_filter.first.return_value = MagicMock(prompt_content="db prompt")
        mock_query.filter.return_value = mock_filter
        mock_session.query.return_value = mock_query

        mock_factory = MagicMock(return_value=MagicMock(__enter__=MagicMock(return_value=mock_session), __exit__=MagicMock(return_value=False)))

        with patch.object(reg, "_db_session") as mock_db_ctx:
            mock_db_ctx.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db_ctx.return_value.__exit__ = MagicMock(return_value=False)
            result = reg._query_db("market_analyst", "en", None)
            assert result == "db prompt"

    def test_returns_none_when_db_empty(self):
        reg = PromptRegistry()
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_filter.first.return_value = None
        mock_query.filter.return_value = mock_filter
        mock_session.query.return_value = mock_query

        with patch.object(reg, "_db_session") as mock_db_ctx:
            mock_db_ctx.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db_ctx.return_value.__exit__ = MagicMock(return_value=False)
            result = reg._query_db("market_analyst", "en", None)
            assert result is None

    def test_user_specific_override_takes_priority(self):
        """When user_id is given and a user-specific row exists, return it."""
        reg = PromptRegistry()
        mock_session = MagicMock()
        mock_query = MagicMock()

        # First call (user-specific filter) returns a row
        user_row = MagicMock(prompt_content="user custom prompt")
        # Second call (global filter) returns a different row
        global_row = MagicMock(prompt_content="global prompt")

        mock_filter = MagicMock()
        mock_filter.first.side_effect = [user_row, global_row]
        mock_query.filter.return_value = mock_filter
        mock_session.query.return_value = mock_query

        with patch.object(reg, "_db_session") as mock_db_ctx:
            mock_db_ctx.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db_ctx.return_value.__exit__ = MagicMock(return_value=False)
            result = reg._query_db("market_analyst", "zh", user_id=42)
            assert result == "user custom prompt"

    def test_user_specific_falls_back_to_global(self):
        """When user_id is given but no user-specific row, fall back to global."""
        reg = PromptRegistry()
        mock_session = MagicMock()
        mock_query = MagicMock()

        # First call (user-specific filter) returns None
        # Second call (global filter) returns a row
        global_row = MagicMock(prompt_content="global prompt")

        mock_filter = MagicMock()
        mock_filter.first.side_effect = [None, global_row]
        mock_query.filter.return_value = mock_filter
        mock_session.query.return_value = mock_query

        with patch.object(reg, "_db_session") as mock_db_ctx:
            mock_db_ctx.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db_ctx.return_value.__exit__ = MagicMock(return_value=False)
            result = reg._query_db("market_analyst", "zh", user_id=42)
            assert result == "global prompt"


class TestGetPrompt:
    def test_fallback_to_code_default_when_no_db(self):
        """When DB is not configured, should return code default."""
        reg = PromptRegistry()
        for agent_key in ALL_AGENT_KEYS:
            result = reg.get_prompt(agent_key, "en")
            assert isinstance(result, str)
            assert len(result) > 0

    def test_unknown_agent_raises_key_error(self):
        reg = PromptRegistry()
        with pytest.raises(KeyError):
            reg.get_prompt("nonexistent_agent", "en")

    def test_convenience_function_works(self):
        """Module-level get_prompt() should work."""
        result = get_prompt("market_analyst", "en")
        assert isinstance(result, str)
        assert len(result) > 0


class TestSingleton:
    def test_module_level_registry_exists(self):
        assert _registry is not None
        assert isinstance(_registry, PromptRegistry)
