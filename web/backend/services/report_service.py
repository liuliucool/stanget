import re
from pathlib import Path
from ..models import AnalysisTask


def _extract_field(text: str, *headers: str) -> str | None:
    """Extract text under a markdown heading (## or ###)."""
    for header in headers:
        pattern = rf"(?:^|\n)#+\s*{re.escape(header)}[:\s]*\n(.*?)(?=\n#+\s|\Z)"
        m = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def _extract_trader_fields(text: str) -> dict:
    """Extract structured fields from trader plan markdown."""
    fields = {}
    for key, *headers in [
        ("entry_price", "入场价", "Entry Price", "entry price"),
        ("stop_loss", "止损价", "Stop Loss", "stop loss"),
        ("position_sizing", "仓位建议", "Position Sizing", "position sizing"),
    ]:
        val = _extract_field(text, *headers)
        if val:
            fields[key] = val[:500]
    return fields


def _extract_decision_fields(text: str) -> dict:
    """Extract structured fields from portfolio decision markdown."""
    fields = {}
    for key, *headers in [
        ("target_price", "目标价", "Price Target", "price target"),
        ("time_horizon", "持仓周期", "Time Horizon", "time horizon"),
        ("executive_summary", "摘要", "Executive Summary", "executive summary"),
    ]:
        val = _extract_field(text, *headers)
        if val:
            fields[key] = val[:1000]
    return fields


def get_report_content(task: AnalysisTask) -> dict:
    report_dir = Path(task.report_dir) if task.report_dir else None
    result = {
        "task_id": task.id,
        "ticker": task.ticker,
        "analysis_date": task.analysis_date,
        "signal": task.signal,
        "target_price": None,
        "stop_loss": None,
        "time_horizon": None,
        "position_sizing": None,
        "market_report": None,
        "sentiment_report": None,
        "news_report": None,
        "fundamentals_report": None,
        "investment_plan": None,
        "trader_plan": None,
        "risk_debate": None,
        "final_decision": None,
    }
    if not report_dir or not report_dir.exists():
        return result

    file_map = {
        "market_report": "market.md",
        "sentiment_report": "sentiment.md",
        "news_report": "news.md",
        "fundamentals_report": "fundamentals.md",
    }
    for key, filename in file_map.items():
        fpath = report_dir / "1_analysts" / filename
        if fpath.exists():
            result[key] = fpath.read_text(encoding="utf-8")

    rdir = report_dir / "2_research"
    if rdir.exists():
        parts = []
        for name, fn in [("bull.md", "多头研究员"), ("bear.md", "空头研究员"), ("manager.md", "研究经理")]:
            p = rdir / fn
            if p.exists():
                parts.append(f"### {name}\n{p.read_text(encoding='utf-8')}")
        if parts:
            result["investment_plan"] = "\n\n".join(parts)

    tdir = report_dir / "3_trading"
    if (tdir / "trader.md").exists():
        trader_text = (tdir / "trader.md").read_text(encoding="utf-8")
        result["trader_plan"] = trader_text
        result.update(_extract_trader_fields(trader_text))

    riskdir = report_dir / "4_risk"
    if riskdir.exists():
        parts = []
        for name, fn in [("aggressive.md", "激进分析师"), ("conservative.md", "保守分析师"), ("neutral.md", "中性分析师")]:
            p = riskdir / fn
            if p.exists():
                parts.append(f"### {name}\n{p.read_text(encoding='utf-8')}")
        if parts:
            result["risk_debate"] = "\n\n".join(parts)

    pmdir = report_dir / "5_portfolio"
    if (pmdir / "decision.md").exists():
        decision_text = (pmdir / "decision.md").read_text(encoding="utf-8")
        result["final_decision"] = decision_text
        # Extract structured fields from decision, but don't overwrite trader fields
        decision_fields = _extract_decision_fields(decision_text)
        for k, v in decision_fields.items():
            if not result.get(k):
                result[k] = v

    return result
