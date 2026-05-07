from pathlib import Path
from ..models import AnalysisTask


def get_report_content(task: AnalysisTask) -> dict:
    report_dir = Path(task.report_dir) if task.report_dir else None
    result = {
        "task_id": task.id,
        "ticker": task.ticker,
        "analysis_date": task.analysis_date,
        "signal": task.signal,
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
        result["trader_plan"] = (tdir / "trader.md").read_text(encoding="utf-8")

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
        result["final_decision"] = (pmdir / "decision.md").read_text(encoding="utf-8")

    return result
