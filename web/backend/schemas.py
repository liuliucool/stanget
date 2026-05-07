import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field


# --- Auth ---
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    username: str
    password: str


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=128)


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: Literal["admin", "user"]
    is_active: bool
    created_at: datetime.datetime
    last_login: Optional[datetime.datetime]

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


# --- Analysis ---
class AnalysisCreate(BaseModel):
    ticker: str
    analysis_date: str
    output_language: str = "Chinese"
    analysts: list[str] = ["market", "social", "news", "fundamentals"]
    llm_provider: str = "openai"
    deep_think_llm: str = "gpt-5.4"
    quick_think_llm: str = "gpt-5.4-mini"
    max_debate_rounds: int = 3
    max_risk_discuss_rounds: int = 3
    data_vendors: Optional[dict] = None
    checkpoint_enabled: bool = False
    backend_url: Optional[str] = None
    google_thinking_level: Optional[str] = None
    openai_reasoning_effort: Optional[str] = None
    anthropic_effort: Optional[str] = None
    agent_prompt_language: str = "Chinese"
    max_recur_limit: int = 100


class BatchAnalysisCreate(BaseModel):
    tickers: list[str] = Field(..., min_length=1, max_length=10, description="股票代码列表，最多10只")
    analysis_date: str
    output_language: str = "Chinese"
    analysts: list[str] = ["market", "social", "news", "fundamentals"]
    llm_provider: str = "openai"
    deep_think_llm: str = "gpt-5.4"
    quick_think_llm: str = "gpt-5.4-mini"
    max_debate_rounds: int = 3
    max_risk_discuss_rounds: int = 3
    data_vendors: Optional[dict] = None
    checkpoint_enabled: bool = False
    backend_url: Optional[str] = None
    google_thinking_level: Optional[str] = None
    openai_reasoning_effort: Optional[str] = None
    anthropic_effort: Optional[str] = None
    agent_prompt_language: str = "Chinese"
    max_recur_limit: int = 100


class BatchAnalysisResponse(BaseModel):
    batch_id: str
    task_ids: list[int]
    tickers: list[str]
    status: str = "submitted"


class AnalysisResponse(BaseModel):
    id: int
    ticker: str
    analysis_date: str
    status: str
    signal: Optional[str]
    return_pct: Optional[float]
    created_at: datetime.datetime
    completed_at: Optional[datetime.datetime]

    class Config:
        from_attributes = True


class AnalysisDetail(AnalysisResponse):
    config: Optional[dict]
    report_dir: Optional[str]


# --- System Config ---
class ConfigUpdate(BaseModel):
    key: str
    value: dict


class ConfigResponse(BaseModel):
    key: str
    value: dict
    updated_at: datetime.datetime

    class Config:
        from_attributes = True


# --- User Management ---
class UserUpdate(BaseModel):
    email: Optional[str] = None
    role: Optional[Literal["admin", "user"]] = None
    is_active: Optional[bool] = None


# --- Prompt Management ---
class PromptUpdate(BaseModel):
    language: str  # "zh" or "en"
    prompt_content: str


class PromptResponse(BaseModel):
    id: int
    agent_key: str
    language: str
    prompt_content: str
    user_id: Optional[int] = None
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True
