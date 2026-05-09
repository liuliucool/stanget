from tradingagents.agents.utils.prompt_registry import get_prompt
from tradingagents.dataflows.config import get_config


def create_bear_researcher(llm):
    def bear_node(state) -> dict:
        investment_debate_state = state["investment_debate_state"]
        history = investment_debate_state.get("history", "")
        bear_history = investment_debate_state.get("bear_history", "")

        current_response = investment_debate_state.get("current_response", "")
        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]

        config = get_config()
        language = config.get("agent_prompt_language", "Chinese")
        lang_key = "zh" if language.strip().lower() != "english" else "en"
        user_id = config.get("user_id")
        prompt_template = get_prompt("bear_researcher", lang_key, user_id)
        prompt = prompt_template.format(
            company_name=state.get("company_of_interest", ""),
            ticker=state.get("company_of_interest", ""),
            market_research_report=market_research_report,
            sentiment_report=sentiment_report,
            news_report=news_report,
            fundamentals_report=fundamentals_report,
            history=history,
            current_response=current_response,
        )

        response = llm.invoke(prompt)

        argument = f"Bear Analyst: {response.content}"

        new_investment_debate_state = {
            "history": history + "\n" + argument,
            "bear_history": bear_history + "\n" + argument,
            "bull_history": investment_debate_state.get("bull_history", ""),
            "current_response": argument,
            "count": investment_debate_state["count"] + 1,
        }

        return {"investment_debate_state": new_investment_debate_state}

    return bear_node
