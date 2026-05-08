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


# --- Collector ---
class CollectorResponse(BaseModel):
    name: str
    display_name: str
    description: Optional[str] = None
    fields: Optional[list[str]] = None
    category: str
    is_enabled: bool
    params_schema: Optional[dict] = None
    default_params: Optional[dict] = None
    target_table: Optional[str] = None
    last_sync: Optional[str] = None
    last_status: Optional[str] = None
    last_count: int = 0


class RunCollectorRequest(BaseModel):
    params: Optional[dict] = None
    force: bool = False


class RunAllRequest(BaseModel):
    force: bool = False


class CollectionLogResponse(BaseModel):
    id: int
    collector_id: int
    status: str
    params: Optional[dict] = None
    records_count: int = 0
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_ms: Optional[int] = None


class BatchRunResponse(BaseModel):
    status: str
    total: int
    completed: int
    failed: int
    duration_ms: int


class DataStatsResponse(BaseModel):
    tables: list[dict]
    total_records: int


# --- Collector Config ---
class CollectorConfigItem(BaseModel):
    key: str
    value: str
    category: str = "general"
    description: Optional[str] = None


class CollectorConfigUpdate(BaseModel):
    value: str


class SyncSuggestion(BaseModel):
    table: str
    collector: Optional[str] = None
    collector_display: Optional[str] = None
    level: str  # critical/warning/info
    reason: str
    last_updated: Optional[str] = None
    record_count: int = 0
