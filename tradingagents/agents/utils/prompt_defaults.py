"""Default prompt content for all agent roles.

This module provides ``get_default_prompt(agent_key, language)`` which
returns the hard-coded prompt string used when no database override exists.
Task 1.2 will populate these with the actual prompt content; until then
the values are placeholder stubs so that PromptRegistry can be developed
and tested independently.
"""

from typing import Dict

# ---------------------------------------------------------------------------
# Prompt content – keyed by (agent_key, language)
# ---------------------------------------------------------------------------

_DEFAULTS: Dict[tuple[str, str], str] = {
    # Market Analyst
    ("market_analyst", "en"): "You are a market analyst. Analyze market data.",
    ("market_analyst", "zh"): "你是一名市场分析师。分析市场数据。",
    # Sentiment Analyst
    ("sentiment_analyst", "en"): "You are a sentiment analyst. Analyze market sentiment.",
    ("sentiment_analyst", "zh"): "你是一名情绪分析师。分析市场情绪。",
    # News Analyst
    ("news_analyst", "en"): "You are a news analyst. Analyze financial news.",
    ("news_analyst", "zh"): "你是一名新闻分析师。分析财经新闻。",
    # Fundamentals Analyst
    ("fundamentals_analyst", "en"): "You are a fundamentals analyst. Analyze company fundamentals.",
    ("fundamentals_analyst", "zh"): "你是一名基本面分析师。分析公司基本面。",
    # Bull Researcher
    ("bull_researcher", "en"): "You are a bull researcher. Argue the bullish case.",
    ("bull_researcher", "zh"): "你是一名看多研究员。论证看多观点。",
    # Bear Researcher
    ("bear_researcher", "en"): "You are a bear researcher. Argue the bearish case.",
    ("bear_researcher", "zh"): "你是一名看空研究员。论证看空观点。",
    # Research Manager
    ("research_manager", "en"): "You are a research manager. Coordinate research.",
    ("research_manager", "zh"): "你是一名研究经理。协调研究工作。",
    # Trader
    ("trader", "en"): "You are a trader. Make trading decisions.",
    ("trader", "zh"): "你是一名交易员。做出交易决策。",
    # Aggressive Debator
    ("aggressive_debator", "en"): "You are an aggressive debator. Argue aggressively.",
    ("aggressive_debator", "zh"): "你是一名激进辩手。进行激进辩论。",
    # Conservative Debator
    ("conservative_debator", "en"): "You are a conservative debator. Argue conservatively.",
    ("conservative_debator", "zh"): "你是一名保守辩手。进行保守辩论。",
    # Neutral Debator
    ("neutral_debator", "en"): "You are a neutral debator. Argue from a balanced perspective.",
    ("neutral_debator", "zh"): "你是一名中立辩手。从平衡角度辩论。",
    # Portfolio Manager
    ("portfolio_manager", "en"): "You are a portfolio manager. Make portfolio decisions.",
    ("portfolio_manager", "zh"): "你是一名投资组合经理。做出投资组合决策。",
}

ALL_AGENT_KEYS = [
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


def get_default_prompt(agent_key: str, language: str) -> str:
    """Return the code-level default prompt for *agent_key* in *language*.

    Parameters
    ----------
    agent_key:
        One of the 12 recognised agent role names.
    language:
        ``"en"`` or ``"zh"``.

    Raises
    ------
    KeyError
        If *agent_key* is not a recognised agent role, or if *language*
        is not ``"en"`` / ``"zh"``.
    """
    try:
        return _DEFAULTS[(agent_key, language)]
    except KeyError:
        if agent_key not in ALL_AGENT_KEYS:
            raise KeyError(
                f"Unknown agent_key {agent_key!r}. "
                f"Valid keys: {ALL_AGENT_KEYS}"
            ) from None
        raise KeyError(
            f"No default prompt for agent_key={agent_key!r}, language={language!r}. "
            f"Supported languages: 'en', 'zh'."
        ) from None
