"""Tests for the CollectorRegistry."""

import pytest

from tradingagents.collectors.registry import CollectorRegistry


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _DummyCollectorA:
    """Minimal stub for testing registry operations."""
    name = "dummy_a"
    category = "cat_alpha"


class _DummyCollectorB:
    """Minimal stub for testing registry operations."""
    name = "dummy_b"
    category = "cat_beta"


class _DummyCollectorC:
    """Minimal stub in the same category as A."""
    name = "dummy_c"
    category = "cat_alpha"


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCollectorRegistry:
    """Tests for CollectorRegistry."""

    def test_register_and_get(self):
        """Registering a collector makes it retrievable by name."""
        reg = CollectorRegistry()
        reg.register(_DummyCollectorA)
        assert reg.get("dummy_a") is _DummyCollectorA

    def test_get_unknown_raises_key_error(self):
        """Getting an unregistered name raises KeyError."""
        reg = CollectorRegistry()
        with pytest.raises(KeyError, match="Unknown collector"):
            reg.get("does_not_exist")

    def test_list_all(self):
        """list_all returns every registered collector."""
        reg = CollectorRegistry()
        reg.register(_DummyCollectorA)
        reg.register(_DummyCollectorB)
        result = reg.list_all()
        assert _DummyCollectorA in result
        assert _DummyCollectorB in result
        assert len(result) == 2

    def test_list_by_category(self):
        """list_by_category filters collectors by their category attribute."""
        reg = CollectorRegistry()
        reg.register(_DummyCollectorA)
        reg.register(_DummyCollectorB)
        reg.register(_DummyCollectorC)

        alpha = reg.list_by_category("cat_alpha")
        assert _DummyCollectorA in alpha
        assert _DummyCollectorC in alpha
        assert _DummyCollectorB not in alpha

        beta = reg.list_by_category("cat_beta")
        assert beta == [_DummyCollectorB]

    def test_register_same_name_overwrites(self):
        """Registering a collector with an existing name overwrites the previous one."""
        reg = CollectorRegistry()

        class _First:
            name = "dup"
            category = "x"

        class _Second:
            name = "dup"
            category = "y"

        reg.register(_First)
        reg.register(_Second)
        assert reg.get("dup") is _Second
        assert len(reg.list_all()) == 1
