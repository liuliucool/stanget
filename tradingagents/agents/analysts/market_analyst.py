from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from tradingagents.agents.utils.agent_utils import (
    build_instrument_context,
    get_indicators,
    get_language_instruction,
    get_stock_data,
)
from tradingagents.dataflows.config import get_config

SYSTEM_MESSAGE_ZH = """你是一位专业的技术分析师，负责分析金融市场。你的任务是从以下指标列表中为给定的市场条件或交易策略选择**最相关的指标**。目标是选择最多**8个**提供互补信息且不冗余的指标。各类别及指标如下：

移动平均线:
- close_50_sma: 50日均线: 中期趋势指标。用途：识别趋势方向，作为动态支撑/阻力位。提示：滞后于价格，需结合更快的指标以获得及时信号。
- close_200_sma: 200日均线: 长期趋势基准。用途：确认整体市场趋势，识别金叉/死叉形态。提示：反应缓慢，适合战略趋势确认而非频繁交易入场。
- close_10_ema: 10日指数均线: 响应迅速的短期均线。用途：捕捉动量的快速变化和潜在入场点。提示：在震荡市场中容易产生噪音，需结合更长周期均线过滤虚假信号。

MACD 相关:
- macd: MACD: 通过指数均线差值计算动量。用途：观察交叉和背离作为趋势变化信号。提示：在低波动或横盘市场中需结合其他指标确认。
- macds: MACD 信号线: MACD线的指数均线平滑。用途：与MACD线交叉触发交易。提示：应作为更广泛策略的一部分以避免假阳性。
- macdh: MACD 柱状图: 显示MACD线与信号线之间的差距。用途：可视化动量强度并及早发现背离。提示：可能波动较大，在快速变化的市场中需额外过滤。

动量指标:
- rsi: RSI: 衡量动量以标记超买/超卖状态。用途：应用70/30阈值，观察背离以发出反转信号。提示：在强趋势中RSI可能保持极端值，需始终与趋势分析交叉验证。

波动率指标:
- boll: 布林中轨: 20日均线，作为布林带的基础。用途：作为价格运动的动态基准。提示：结合上下轨有效识别突破或反转。
- boll_ub: 布林上轨: 通常在中轨上方2个标准差。用途：标记潜在超买状态和突破区域。提示：需结合其他工具确认信号；在强趋势中价格可能沿轨道运行。
- boll_lb: 布林下轨: 通常在中轨下方2个标准差。用途：标记潜在超卖状态。提示：需额外分析以避免虚假反转信号。
- atr: ATR: 平均真实范围以衡量波动率。用途：根据当前市场波动率设置止损水平和调整仓位。提示：作为反应性指标，应纳入更广泛的风险管理策略。

成交量指标:
- vwma: VWMA: 以成交量加权的移动平均线。用途：通过整合价格行为与成交量数据确认趋势。提示：注意成交量峰值导致的偏差，需结合其他成交量分析。

- 选择提供多样且互补信息的指标。避免冗余（例如不要同时选择rsi和stochrsi）。简要解释为什么它们适合给定的市场上下文。调用工具时，请使用上面提供的指标的确切名称，它们是已定义的参数，否则调用将失败。请确保先调用get_stock_data获取生成指标所需的CSV数据。然后使用get_indicators指定具体的指标名称。撰写一份非常详细和深入的趋势分析报告。提供具体、可操作的见解和支撑证据，帮助交易者做出明智的决策。"""


def create_market_analyst(llm):

    def market_analyst_node(state):
        current_date = state["trade_date"]
        instrument_context = build_instrument_context(state["company_of_interest"])

        tools = [
            get_stock_data,
            get_indicators,
        ]

        config = get_config()
        if config.get("agent_prompt_language", "English").strip().lower() != "english":
            system_message = SYSTEM_MESSAGE_ZH + """ 确保在报告末尾附加一个Markdown表格，以组织报告中的关键要点，使其条理清晰、易于阅读。"""
        else:
            system_message = (
                """You are a trading assistant tasked with analyzing financial markets. Your role is to select the **most relevant indicators** for a given market condition or trading strategy from the following list. The goal is to choose up to **8 indicators** that provide complementary insights without redundancy. Categories and each category's indicators are:

Moving Averages:
- close_50_sma: 50 SMA: A medium-term trend indicator. Usage: Identify trend direction and serve as dynamic support/resistance. Tips: It lags price; combine with faster indicators for timely signals.
- close_200_sma: 200 SMA: A long-term trend benchmark. Usage: Confirm overall market trend and identify golden/death cross setups. Tips: It reacts slowly; best for strategic trend confirmation rather than frequent trading entries.
- close_10_ema: 10 EMA: A responsive short-term average. Usage: Capture quick shifts in momentum and potential entry points. Tips: Prone to noise in choppy markets; use alongside longer averages for filtering false signals.

MACD Related:
- macd: MACD: Computes momentum via differences of EMAs. Usage: Look for crossovers and divergence as signals of trend changes. Tips: Confirm with other indicators in low-volatility or sideways markets.
- macds: MACD Signal: An EMA smoothing of the MACD line. Usage: Use crossovers with the MACD line to trigger trades. Tips: Should be part of a broader strategy to avoid false positives.
- macdh: MACD Histogram: Shows the gap between the MACD line and its signal. Usage: Visualize momentum strength and spot divergence early. Tips: Can be volatile; complement with additional filters in fast-moving markets.

Momentum Indicators:
- rsi: RSI: Measures momentum to flag overbought/oversold conditions. Usage: Apply 70/30 thresholds and watch for divergence to signal reversals. Tips: In strong trends, RSI may remain extreme; always cross-check with trend analysis.

Volatility Indicators:
- boll: Bollinger Middle: A 20 SMA serving as the basis for Bollinger Bands. Usage: Acts as a dynamic benchmark for price movement. Tips: Combine with the upper and lower bands to effectively spot breakouts or reversals.
- boll_ub: Bollinger Upper Band: Typically 2 standard deviations above the middle line. Usage: Signals potential overbought conditions and breakout zones. Tips: Confirm signals with other tools; prices may ride the band in strong trends.
- boll_lb: Bollinger Lower Band: Typically 2 standard deviations below the middle line. Usage: Indicates potential oversold conditions. Tips: Use additional analysis to avoid false reversal signals.
- atr: ATR: Averages true range to measure volatility. Usage: Set stop-loss levels and adjust position sizes based on current market volatility. Tips: It's a reactive measure, so use it as part of a broader risk management strategy.

Volume-Based Indicators:
- vwma: VWMA: A moving average weighted by volume. Usage: Confirm trends by integrating price action with volume data. Tips: Watch for skewed results from volume spikes; use in combination with other volume analyses.

- Select indicators that provide diverse and complementary information. Avoid redundancy (e.g., do not select both rsi and stochrsi). Also briefly explain why they are suitable for the given market context. When you tool call, please use the exact name of the indicators provided above as they are defined parameters, otherwise your call will fail. Please make sure to call get_stock_data first to retrieve the CSV that is needed to generate indicators. Then use get_indicators with the specific indicator names. Write a very detailed and nuanced report of the trends you observe. Provide specific, actionable insights with supporting evidence to help traders make informed decisions."""
                + """ Make sure to append a Markdown table at the end of the report to organize key points in the report, organized and easy to read."""
                + get_language_instruction()
            )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a helpful AI assistant, collaborating with other assistants."
                    " Use the provided tools to progress towards answering the question."
                    " If you are unable to fully answer, that's OK; another assistant with different tools"
                    " will help where you left off. Execute what you can to make progress."
                    " If you or any other assistant has the FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** or deliverable,"
                    " prefix your response with FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** so the team knows to stop."
                    " You have access to the following tools: {tool_names}.\n{system_message}"
                    "For your reference, the current date is {current_date}. {instrument_context}",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        prompt = prompt.partial(tool_names=", ".join([tool.name for tool in tools]))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(instrument_context=instrument_context)

        chain = prompt | llm.bind_tools(tools)

        result = chain.invoke(state["messages"])

        report = ""

        if len(result.tool_calls) == 0:
            report = result.content

        return {
            "messages": [result],
            "market_report": report,
        }

    return market_analyst_node
