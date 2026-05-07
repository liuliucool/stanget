# TradingAgents Web 前端实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 TradingAgents 构建 FastAPI + Vue 3 全功能 Web 前端，替代 CLI，支持多用户、角色权限、全中文化。

**Architecture:** FastAPI 后端提供 REST API + WebSocket，Vue 3 + Element Plus + ECharts 前端，SQLite 起步可切 PostgreSQL，JWT 认证。

**Tech Stack:** FastAPI, SQLAlchemy, Vue 3, TypeScript, Vite, Element Plus, ECharts, Pinia, Vue Router, Axios, WebSocket

---

## Phase 1: 后端基础

### Task 1: 项目脚手架 + 数据库模型

**Files:**
- Create: `web/backend/__init__.py`
- Create: `web/backend/config.py`
- Create: `web/backend/database.py`
- Create: `web/backend/models.py`
- Create: `web/backend/schemas.py`
- Create: `web/backend/requirements.txt`
- Create: `web/backend/main.py`

- [ ] **Step 1: 创建后端目录和依赖文件**

```bash
mkdir -p web/backend/routers web/backend/services
```

Create `web/backend/requirements.txt`:
```txt
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.35
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9
pydantic==2.9.0
aiosqlite==0.20.0
```

Create `web/backend/__init__.py`:
```python
```

- [ ] **Step 2: 创建配置模块**

Create `web/backend/config.py`:
```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = WEB_DIR / "data"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'tradingagents.db'}")
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-in-production-use-openssl-rand-hex-32")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Create data dir
DATA_DIR.mkdir(parents=True, exist_ok=True)
```

- [ ] **Step 3: 创建数据库连接模块**

Create `web/backend/database.py`:
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from web.backend.config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 4: 创建数据模型**

Create `web/backend/models.py`:
```python
import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from web.backend.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(10), nullable=False, default="user")  # "admin" | "user"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    tasks = relationship("AnalysisTask", back_populates="user")


class AnalysisTask(Base):
    __tablename__ = "analysis_tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    ticker = Column(String(20), nullable=False)
    analysis_date = Column(String(10), nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    config = Column(JSON, nullable=True)
    signal = Column(String(20), nullable=True)
    return_pct = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    report_dir = Column(String(500), nullable=True)

    user = relationship("User", back_populates="tasks")


class SystemConfig(Base):
    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(JSON, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
```

- [ ] **Step 5: 创建 Pydantic schemas**

Create `web/backend/schemas.py`:
```python
import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


# --- Auth ---
class UserCreate(BaseModel):
    username: str
    email: str
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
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
    data_vendors: dict = None
    checkpoint_enabled: bool = False
    backend_url: Optional[str] = None
    google_thinking_level: Optional[str] = None
    openai_reasoning_effort: Optional[str] = None
    anthropic_effort: Optional[str] = None
    agent_prompt_language: str = "Chinese"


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
    role: Optional[str] = None
    is_active: Optional[bool] = None
```

- [ ] **Step 6: 创建 FastAPI 入口**

Create `web/backend/main.py`:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from web.backend.database import engine, Base
from web.backend.routers import auth, analysis, config, users, reports

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TradingAgents API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["分析任务"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告"])
app.include_router(config.router, prefix="/api/config", tags=["系统配置"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 7: 创建空 router 文件**

Create `web/backend/routers/__init__.py`:
```python
```

Create `web/backend/routers/auth.py`:
```python
from fastapi import APIRouter

router = APIRouter()
```

Create `web/backend/routers/analysis.py`:
```python
from fastapi import APIRouter

router = APIRouter()
```

Create `web/backend/routers/reports.py`:
```python
from fastapi import APIRouter

router = APIRouter()
```

Create `web/backend/routers/config.py`:
```python
from fastapi import APIRouter

router = APIRouter()
```

Create `web/backend/routers/users.py`:
```python
from fastapi import APIRouter

router = APIRouter()
```

Create `web/backend/services/__init__.py`:
```python
```

- [ ] **Step 8: 安装依赖并验证服务启动**

```bash
cd C:\Users\Liuli\code\PycharmProjects\TradingAgents-0.2.4
pip install -r web/backend/requirements.txt
python -m uvicorn web.backend.main:app --host 127.0.0.1 --port 8000
# 在另一个终端测试:
curl http://127.0.0.1:8000/api/health
# 预期: {"status":"ok"}
```

- [ ] **Step 9: Commit**

```bash
git add web/backend/
git commit -m "feat(web): backend scaffolding with DB models and FastAPI entry"
```

---

### Task 2: 认证系统（JWT + 登录/注册）

**Files:**
- Create: `web/backend/auth.py`
- Modify: `web/backend/routers/auth.py`

- [ ] **Step 1: 创建认证工具模块**

Create `web/backend/auth.py`:
```python
import datetime
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from web.backend.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from web.backend.database import get_db
from web.backend.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: Optional[datetime.timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.datetime.utcnow() + (expires_delta or datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user
```

- [ ] **Step 2: 实现认证路由**

Modify `web/backend/routers/auth.py`:
```python
import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from web.backend.database import get_db
from web.backend.models import User
from web.backend.schemas import UserCreate, UserLogin, UserResponse, Token
from web.backend.auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="邮箱已被注册")

    # First user becomes admin
    is_first = db.query(User).count() == 0
    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        role="admin" if is_first else "user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    user.last_login = datetime.datetime.utcnow()
    db.commit()

    token = create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/password")
def change_password(
    old_password: str,
    new_password: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(old_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="旧密码错误")
    current_user.password_hash = hash_password(new_password)
    db.commit()
    return {"message": "密码修改成功"}
```

- [ ] **Step 3: 测试认证接口**

```bash
# 启动服务
python -m uvicorn web.backend.main:app --port 8000

# 注册第一个用户（自动成为管理员）
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","email":"admin@test.com","password":"admin123"}'
# 预期: 201, role="admin"

# 登录
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
# 预期: 200, {"access_token":"...","token_type":"bearer"}

# 获取当前用户（用返回的 token）
curl http://127.0.0.1:8000/api/auth/me \
  -H "Authorization: Bearer <token>"
# 预期: 200, 用户信息
```

- [ ] **Step 4: Commit**

```bash
git add web/backend/auth.py web/backend/routers/auth.py
git commit -m "feat(web): JWT authentication with login/register"
```

---

### Task 3: 分析任务 API

**Files:**
- Create: `web/backend/services/analysis_service.py`
- Modify: `web/backend/routers/analysis.py`

- [ ] **Step 1: 创建分析服务**

Create `web/backend/services/analysis_service.py`:
```python
import datetime
import json
import asyncio
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from web.backend.models import AnalysisTask
from web.backend.schemas import AnalysisCreate
from tradingagents.default_config import DEFAULT_CONFIG


def build_config(data: AnalysisCreate) -> dict:
    config = DEFAULT_CONFIG.copy()
    config["llm_provider"] = data.llm_provider
    config["deep_think_llm"] = data.deep_think_llm
    config["quick_think_llm"] = data.quick_think_llm
    config["max_debate_rounds"] = data.max_debate_rounds
    config["max_risk_discuss_rounds"] = data.max_risk_discuss_rounds
    config["output_language"] = data.output_language
    config["checkpoint_enabled"] = data.checkpoint_enabled
    config["backend_url"] = data.backend_url
    config["google_thinking_level"] = data.google_thinking_level
    config["openai_reasoning_effort"] = data.openai_reasoning_effort
    config["anthropic_effort"] = data.anthropic_effort
    config["agent_prompt_language"] = data.agent_prompt_language
    if data.data_vendors:
        config["data_vendors"] = data.data_vendors
    return config


def create_task(db: Session, user_id: int, data: AnalysisCreate) -> AnalysisTask:
    config = build_config(data)
    task = AnalysisTask(
        user_id=user_id,
        ticker=data.ticker.upper(),
        analysis_date=data.analysis_date,
        status="pending",
        config=config,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_user_tasks(db: Session, user_id: int, limit: int = 50) -> list[AnalysisTask]:
    return (
        db.query(AnalysisTask)
        .filter(AnalysisTask.user_id == user_id)
        .order_by(AnalysisTask.created_at.desc())
        .limit(limit)
        .all()
    )


def get_all_tasks(db: Session, limit: int = 100) -> list[AnalysisTask]:
    return db.query(AnalysisTask).order_by(AnalysisTask.created_at.desc()).limit(limit).all()


def get_task(db: Session, task_id: int) -> Optional[AnalysisTask]:
    return db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()


def delete_task(db: Session, task_id: int) -> bool:
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        return False
    db.delete(task)
    db.commit()
    return True
```

- [ ] **Step 2: 实现分析任务路由**

Modify `web/backend/routers/analysis.py`:
```python
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from web.backend.database import get_db
from web.backend.models import User
from web.backend.schemas import AnalysisCreate, AnalysisResponse, AnalysisDetail
from web.backend.auth import get_current_user, require_admin
from web.backend.services.analysis_service import create_task, get_user_tasks, get_all_tasks, get_task, delete_task

router = APIRouter()


@router.post("", response_model=AnalysisResponse, status_code=201)
def create_analysis(
    data: AnalysisCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = create_task(db, current_user.id, data)
    # TODO: background_tasks.add_task(run_analysis, task.id)
    return task


@router.get("", response_model=list[AnalysisResponse])
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        return get_all_tasks(db)
    return get_user_tasks(db, current_user.id)


@router.get("/{task_id}", response_model=AnalysisDetail)
def get_analysis(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="分析任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问此任务")
    return task


@router.delete("/{task_id}")
def delete_analysis(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="分析任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权删除此任务")
    if task.status == "running":
        raise HTTPException(status_code=400, detail="不能删除运行中的任务")
    delete_task(db, task_id)
    return {"message": "删除成功"}
```

- [ ] **Step 3: 测试分析任务 API**

```bash
# 创建分析任务
curl -X POST http://127.0.0.1:8000/api/analysis \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"ticker":"AAPL","analysis_date":"2024-11-19"}'
# 预期: 201, task with status="pending"

# 获取任务列表
curl http://127.0.0.1:8000/api/analysis \
  -H "Authorization: Bearer <token>"
# 预期: 200, task list
```

- [ ] **Step 4: Commit**

```bash
git add web/backend/services/analysis_service.py web/backend/routers/analysis.py
git commit -m "feat(web): analysis task CRUD API"
```

---

### Task 4: 报告 + 配置 + 用户管理 API

**Files:**
- Create: `web/backend/services/report_service.py`
- Create: `web/backend/services/user_service.py`
- Modify: `web/backend/routers/reports.py`
- Modify: `web/backend/routers/config.py`
- Modify: `web/backend/routers/users.py`

- [ ] **Step 1: 创建报告服务**

Create `web/backend/services/report_service.py`:
```python
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from web.backend.models import AnalysisTask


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
    if (rdir / "manager.md").exists():
        parts = []
        for name, fn in [("bull.md", "多头研究员"), ("bear.md", "空头研究员"), ("manager.md", "研究经理")]:
            p = rdir / fn
            if p.exists():
                parts.append(f"### {name}\n{p.read_text(encoding='utf-8')}")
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
        result["risk_debate"] = "\n\n".join(parts)

    pmdir = report_dir / "5_portfolio"
    if (pmdir / "decision.md").exists():
        result["final_decision"] = (pmdir / "decision.md").read_text(encoding="utf-8")

    return result
```

- [ ] **Step 2: 实现报告路由**

Modify `web/backend/routers/reports.py`:
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from web.backend.database import get_db
from web.backend.models import User, AnalysisTask
from web.backend.auth import get_current_user
from web.backend.services.report_service import get_report_content

router = APIRouter()


@router.get("/{task_id}")
def get_report(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问")
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="报告尚未完成")
    return get_report_content(task)


@router.get("/{task_id}/export/markdown")
def export_markdown(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问")
    report_dir = task.report_dir
    if not report_dir:
        raise HTTPException(status_code=404, detail="报告文件不存在")
    from pathlib import Path
    complete = Path(report_dir) / "complete_report.md"
    if not complete.exists():
        raise HTTPException(status_code=404, detail="报告文件不存在")
    return {"content": complete.read_text(encoding="utf-8")}


@router.get("/compare")
def compare_reports(
    task_ids: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ids = [int(x) for x in task_ids.split(",") if x.strip()]
    results = []
    for tid in ids[:5]:
        task = db.query(AnalysisTask).filter(AnalysisTask.id == tid).first()
        if task and (current_user.role == "admin" or task.user_id == current_user.id):
            results.append({
                "task_id": task.id,
                "ticker": task.ticker,
                "analysis_date": task.analysis_date,
                "signal": task.signal,
                "return_pct": task.return_pct,
            })
    return results
```

- [ ] **Step 3: 实现配置路由**

Modify `web/backend/routers/config.py`:
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from web.backend.database import get_db
from web.backend.models import User, SystemConfig
from web.backend.schemas import ConfigUpdate, ConfigResponse
from web.backend.auth import require_admin
from tradingagents.llm_clients.model_catalog import MODEL_OPTIONS

router = APIRouter()


@router.get("")
def get_config(current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    configs = db.query(SystemConfig).all()
    return {c.key: c.value for c in configs}


@router.put("")
def update_config(
    data: ConfigUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    config = db.query(SystemConfig).filter(SystemConfig.key == data.key).first()
    if config:
        config.value = data.value
        config.updated_by = current_user.id
    else:
        config = SystemConfig(key=data.key, value=data.value, updated_by=current_user.id)
        db.add(config)
    db.commit()
    return {"message": "配置已更新", "key": data.key}


@router.get("/models/{provider}")
def get_models(provider: str):
    if provider not in MODEL_OPTIONS:
        raise HTTPException(status_code=404, detail="不支持的提供商")
    return MODEL_OPTIONS[provider]
```

- [ ] **Step 4: 实现用户管理路由**

Modify `web/backend/routers/users.py`:
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from web.backend.database import get_db
from web.backend.models import User
from web.backend.schemas import UserResponse, UserUpdate
from web.backend.auth import require_admin, hash_password

router = APIRouter()


@router.get("", response_model=list[UserResponse])
def list_users(current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.post("", response_model=UserResponse, status_code=201)
def create_user(
    username: str, email: str, password: str, role: str = "user",
    current_user: User = Depends(require_admin), db: Session = Depends(get_db),
):
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(username=username, email=email, password_hash=hash_password(password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int, data: UserUpdate,
    current_user: User = Depends(require_admin), db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if data.email is not None:
        user.email = data.email
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
    db.commit()
    return user


@router.put("/{user_id}/status")
def toggle_user_status(
    user_id: int,
    current_user: User = Depends(require_admin), db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    user.is_active = not user.is_active
    db.commit()
    return {"message": f"用户已{'启用' if user.is_active else '禁用'}", "is_active": user.is_active}


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    current_user: User = Depends(require_admin), db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    db.delete(user)
    db.commit()
    return {"message": "用户已删除"}
```

- [ ] **Step 5: 测试所有新增 API**

```bash
# 系统配置（需管理员 token）
curl http://127.0.0.1:8000/api/config/models/openai
# 预期: 模型列表

# 用户列表
curl http://127.0.0.1:8000/api/users -H "Authorization: Bearer <admin_token>"
# 预期: 用户列表
```

- [ ] **Step 6: Commit**

```bash
git add web/backend/routers/reports.py web/backend/routers/config.py web/backend/routers/users.py web/backend/services/
git commit -m "feat(web): report, config, and user management APIs"
```

---

### Task 5: WebSocket 实时推送

**Files:**
- Create: `web/backend/routers/ws.py`
- Modify: `web/backend/main.py`

- [ ] **Step 1: 实现 WebSocket 管理器和路由**

Create `web/backend/routers/ws.py`:
```python
import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active: Dict[int, Set[WebSocket]] = {}

    async def connect(self, task_id: int, ws: WebSocket):
        await ws.accept()
        self.active.setdefault(task_id, set()).add(ws)

    def disconnect(self, task_id: int, ws: WebSocket):
        if task_id in self.active:
            self.active[task_id].discard(ws)
            if not self.active[task_id]:
                del self.active[task_id]

    async def broadcast(self, task_id: int, message: dict):
        if task_id not in self.active:
            return
        dead = []
        for ws in self.active[task_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active[task_id].discard(ws)


manager = ConnectionManager()


@router.websocket("/analysis/{task_id}")
async def ws_analysis(websocket: WebSocket, task_id: int):
    await manager.connect(task_id, websocket)
    try:
        while True:
            # Keep connection alive, ignore client messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(task_id, websocket)


async def broadcast_status(task_id: int, message: dict):
    await manager.broadcast(task_id, message)
```

- [ ] **Step 2: 注册 WebSocket 路由**

Modify `web/backend/main.py`, 在 `app.include_router(...)` 之后添加:
```python
from web.backend.routers.ws import router as ws_router
app.include_router(ws_router, prefix="/ws", tags=["WebSocket"])
```

- [ ] **Step 3: 测试 WebSocket**

```bash
# 使用 websocat 或浏览器开发者工具
# ws://127.0.0.1:8000/ws/analysis/1
```

- [ ] **Step 4: Commit**

```bash
git add web/backend/routers/ws.py web/backend/main.py
git commit -m "feat(web): WebSocket connection manager for real-time updates"
```

---

## Phase 2: 前端框架

### Task 6: Vue 项目脚手架

**Files:**
- Create: `web/frontend/` (Vite + Vue 3 + TypeScript project)

- [ ] **Step 1: 创建 Vue 项目**

```bash
cd web
npm create vite@latest frontend -- --template vue-ts
cd frontend
npm install
npm install element-plus @element-plus/icons-vue
npm install vue-router@4 pinia axios echarts vue-echarts
npm install @types/node -D
```

- [ ] **Step 2: 配置 Element Plus 深色主题**

Modify `web/frontend/src/main.ts`:
```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'

const app = createApp(App)

// Register all icons
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(createPinia())
app.use(router)
app.use(ElementPlus)
app.mount('#app')
```

- [ ] **Step 3: 启用深色模式**

Modify `web/frontend/index.html`, 在 `<html>` 标签上添加 `class="dark"`:
```html
<html lang="zh-CN" class="dark">
```

- [ ] **Step 4: 验证项目启动**

```bash
cd web/frontend
npm run dev
# 浏览器打开 http://localhost:5173 应看到 Vue + Element Plus 深色页面
```

- [ ] **Step 5: Commit**

```bash
git add web/frontend/
git commit -m "feat(web): Vue 3 + Element Plus + ECharts project scaffolding"
```

---

### Task 7: 路由 + 布局 + i18n

**Files:**
- Create: `web/frontend/src/router/index.ts`
- Create: `web/frontend/src/views/Login.vue`
- Create: `web/frontend/src/views/Layout.vue`
- Create: `web/frontend/src/i18n/index.ts`
- Create: `web/frontend/src/i18n/zh-CN.json`
- Create: `web/frontend/src/stores/user.ts`
- Create: `web/frontend/src/api/index.ts`

- [ ] **Step 1: 创建 API 封装**

Create `web/frontend/src/api/index.ts`:
```typescript
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api
```

- [ ] **Step 2: 创建用户 store**

Create `web/frontend/src/stores/user.ts`:
```typescript
import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api'

interface User {
  id: number
  username: string
  email: string
  role: string
  is_active: boolean
}

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const token = ref(localStorage.getItem('token') || '')

  async function login(username: string, password: string) {
    const { data } = await api.post('/auth/login', { username, password })
    token.value = data.access_token
    localStorage.setItem('token', data.access_token)
    await fetchUser()
  }

  async function fetchUser() {
    try {
      const { data } = await api.get('/auth/me')
      user.value = data
    } catch {
      logout()
    }
  }

  function logout() {
    user.value = null
    token.value = ''
    localStorage.removeItem('token')
  }

  const isAdmin = () => user.value?.role === 'admin'

  return { user, token, login, fetchUser, logout, isAdmin }
})
```

- [ ] **Step 3: 创建路由**

Create `web/frontend/src/router/index.ts`:
```typescript
import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  { path: '/login', name: 'Login', component: () => import('../views/Login.vue') },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', name: 'Dashboard', component: () => import('../views/Dashboard.vue') },
      { path: 'analysis/new', name: 'NewAnalysis', component: () => import('../views/NewAnalysis.vue') },
      { path: 'analysis/:id/monitor', name: 'Monitor', component: () => import('../views/Monitor.vue') },
      { path: 'analysis/:id/report', name: 'Report', component: () => import('../views/Report.vue') },
      { path: 'history', name: 'History', component: () => import('../views/History.vue') },
      { path: 'compare', name: 'Compare', component: () => import('../views/Compare.vue') },
      { path: 'admin/config', name: 'SystemConfig', component: () => import('../views/SystemConfig.vue'), meta: { admin: true } },
      { path: 'admin/users', name: 'UserManage', component: () => import('../views/UserManage.vue'), meta: { admin: true } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const store = useUserStore()
  if (to.meta.requiresAuth && !store.token) {
    return '/login'
  }
  if (store.token && !store.user) {
    await store.fetchUser()
  }
  if (to.meta.admin && store.user?.role !== 'admin') {
    return '/'
  }
})

export default router
```

- [ ] **Step 4: 创建 i18n 中文翻译**

Create `web/frontend/src/i18n/zh-CN.json`:
```json
{
  "app": {
    "name": "TradingAgents",
    "subtitle": "多智能体金融交易框架"
  },
  "nav": {
    "dashboard": "仪表盘",
    "newAnalysis": "新建分析",
    "history": "分析历史",
    "compare": "股票对比",
    "systemConfig": "系统配置",
    "userManage": "用户管理"
  },
  "dashboard": {
    "totalAnalyses": "总分析次数",
    "avgReturn": "平均收益率",
    "sharpeRatio": "夏普比率",
    "runningTasks": "运行中任务",
    "recentAnalyses": "最近分析",
    "viewAll": "查看全部"
  },
  "analysis": {
    "ticker": "股票代码",
    "date": "分析日期",
    "language": "输出语言",
    "analysts": "分析师团队",
    "market": "技术分析师",
    "social": "情绪分析师",
    "news": "新闻分析师",
    "fundamentals": "基本面分析师",
    "provider": "LLM 提供商",
    "quickModel": "快速思考模型",
    "deepModel": "深度思考模型",
    "debateRounds": "辩论轮数",
    "riskRounds": "风控讨论轮数",
    "dataSource": "数据源",
    "startAnalysis": "开始分析",
    "saveAsTemplate": "保存为模板"
  },
  "monitor": {
    "progress": "整体进度",
    "connected": "已连接",
    "messages": "消息流",
    "currentReport": "当前报告",
    "fullReport": "完整报告",
    "llmCalls": "LLM 调用",
    "toolCalls": "工具调用",
    "inputTokens": "输入 Token",
    "outputTokens": "输出 Token",
    "cancel": "取消"
  },
  "report": {
    "signal": "信号",
    "targetPrice": "目标价",
    "stopLoss": "止损价",
    "timeHorizon": "持仓周期",
    "positionSize": "仓位建议",
    "exportPdf": "导出 PDF",
    "exportMd": "导出 Markdown",
    "techAnalysis": "技术分析",
    "sentimentAnalysis": "情绪分析",
    "newsAnalysis": "新闻分析",
    "fundamentalAnalysis": "基本面分析",
    "debate": "多空辩论",
    "riskDiscussion": "风控讨论"
  },
  "signal": {
    "buy": "买入",
    "overweight": "增持",
    "hold": "持有",
    "underweight": "减持",
    "sell": "卖出"
  },
  "status": {
    "pending": "等待中",
    "running": "运行中",
    "completed": "已完成",
    "failed": "失败",
    "cancelled": "已取消"
  },
  "common": {
    "search": "搜索",
    "filter": "筛选",
    "export": "导出",
    "save": "保存",
    "cancel": "取消",
    "confirm": "确认",
    "delete": "删除",
    "edit": "编辑",
    "add": "添加",
    "loading": "加载中...",
    "noData": "暂无数据"
  },
  "login": {
    "title": "登录",
    "username": "用户名",
    "password": "密码",
    "submit": "登录",
    "register": "注册",
    "noAccount": "没有账号？"
  },
  "user": {
    "role": "角色",
    "admin": "管理员",
    "user": "普通用户",
    "active": "启用",
    "disabled": "禁用"
  }
}
```

- [ ] **Step 5: 创建登录页**

Create `web/frontend/src/views/Login.vue`:
```vue
<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'

const router = useRouter()
const store = useUserStore()
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function handleLogin() {
  loading.value = true
  error.value = ''
  try {
    await store.login(username.value, password.value)
    router.push('/')
  } catch (e: any) {
    error.value = e.response?.data?.detail || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <el-card class="login-card">
      <h2 style="text-align:center;margin-bottom:24px;">TradingAgents</h2>
      <p style="text-align:center;color:#8b949e;margin-bottom:24px;">多智能体金融交易框架</p>
      <el-form @submit.prevent="handleLogin">
        <el-form-item>
          <el-input v-model="username" placeholder="用户名" prefix-icon="User" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="password" type="password" placeholder="密码" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-alert v-if="error" :title="error" type="error" show-icon style="margin-bottom:16px;" />
        <el-button type="primary" :loading="loading" @click="handleLogin" style="width:100%;">
          登录
        </el-button>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0d1117;
}
.login-card {
  width: 400px;
  background: #161b22;
  border: 1px solid #30363d;
}
</style>
```

- [ ] **Step 6: 创建布局组件**

Create `web/frontend/src/views/Layout.vue`:
```vue
<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '../stores/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()
const isCollapse = ref(false)

const menuItems = [
  { path: '/', icon: 'DataAnalysis', label: '仪表盘' },
  { path: '/analysis/new', icon: 'Plus', label: '新建分析' },
  { path: '/history', icon: 'List', label: '分析历史' },
  { path: '/compare', icon: 'TrendCharts', label: '股票对比' },
]

const adminItems = [
  { path: '/admin/config', icon: 'Setting', label: '系统配置' },
  { path: '/admin/users', icon: 'User', label: '用户管理' },
]

function handleLogout() {
  store.logout()
  router.push('/login')
}
</script>

<template>
  <el-container style="height:100vh;">
    <el-aside :width="isCollapse ? '64px' : '220px'" style="background:#161b22;border-right:1px solid #30363d;transition:width 0.3s;">
      <div style="padding:16px;text-align:center;border-bottom:1px solid #30363d;">
        <span v-if="!isCollapse" style="color:#58a6ff;font-weight:bold;font-size:16px;">📊 TradingAgents</span>
        <span v-else style="color:#58a6ff;">📊</span>
      </div>
      <el-menu
        :default-active="route.path"
        :collapse="isCollapse"
        background-color="#161b22"
        text-color="#8b949e"
        active-text-color="#58a6ff"
        router
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <template #title>{{ item.label }}</template>
        </el-menu-item>
        <template v-if="store.isAdmin()">
          <el-divider />
          <el-menu-item v-for="item in adminItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.label }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header style="background:#161b22;border-bottom:1px solid #30363d;display:flex;align-items:center;justify-content:space-between;">
        <el-icon style="cursor:pointer;color:#8b949e;" @click="isCollapse = !isCollapse"><Fold /></el-icon>
        <div style="display:flex;align-items:center;gap:12px;">
          <span style="color:#8b949e;font-size:13px;">{{ store.user?.username }}</span>
          <el-tag :type="store.isAdmin() ? 'danger' : 'primary'" size="small">
            {{ store.isAdmin() ? '管理员' : '用户' }}
          </el-tag>
          <el-button text style="color:#8b949e;" @click="handleLogout">退出</el-button>
        </div>
      </el-header>
      <el-main style="background:#0d1117;padding:20px;">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>
```

- [ ] **Step 7: 创建占位页面**

Create `web/frontend/src/views/Dashboard.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">仪表盘（待实现）</div>
</template>
```

Create `web/frontend/src/views/NewAnalysis.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">新建分析（待实现）</div>
</template>
```

Create `web/frontend/src/views/Monitor.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">实时监控（待实现）</div>
</template>
```

Create `web/frontend/src/views/Report.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">分析报告（待实现）</div>
</template>
```

Create `web/frontend/src/views/History.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">分析历史（待实现）</div>
</template>
```

Create `web/frontend/src/views/Compare.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">股票对比（待实现）</div>
</template>
```

Create `web/frontend/src/views/SystemConfig.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">系统配置（待实现）</div>
</template>
```

Create `web/frontend/src/views/UserManage.vue`:
```vue
<template>
  <div style="color:#c9d1d9;">用户管理（待实现）</div>
</template>
```

- [ ] **Step 8: 验证路由和布局**

```bash
cd web/frontend
npm run dev
# 浏览器打开 http://localhost:5173
# 应跳转到登录页，登录后看到侧边栏布局
```

- [ ] **Step 9: Commit**

```bash
git add web/frontend/src/
git commit -m "feat(web): Vue router, layout, i18n, login page, and placeholder views"
```

---

## Phase 3: 核心页面

### Task 8: 仪表盘页面

**Files:**
- Modify: `web/frontend/src/views/Dashboard.vue`

- [ ] **Step 1: 实现仪表盘**

Modify `web/frontend/src/views/Dashboard.vue`:
```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const tasks = ref<any[]>([])
const stats = ref({ total: 0, avgReturn: 0, sharpe: 0, running: 0 })

onMounted(async () => {
  try {
    const { data } = await api.get('/analysis')
    tasks.value = data
    stats.value.total = data.length
    const completed = data.filter((t: any) => t.status === 'completed')
    stats.value.running = data.filter((t: any) => t.status === 'running').length
    if (completed.length) {
      const returns = completed.filter((t: any) => t.return_pct != null).map((t: any) => t.return_pct)
      stats.value.avgReturn = returns.length ? +(returns.reduce((a: number, b: number) => a + b, 0) / returns.length).toFixed(2) : 0
    }
  } catch {}
})

const signalColor = (s: string) => {
  const map: Record<string, string> = { Buy: '#3fb950', Overweight: '#58a6ff', Hold: '#f0883e', Underweight: '#f85149', Sell: '#f85149' }
  return map[s] || '#8b949e'
}

const statusColor = (s: string) => {
  const map: Record<string, string> = { pending: 'warning', running: 'primary', completed: 'success', failed: 'danger', cancelled: 'info' }
  return map[s] || 'info'
}
</script>

<template>
  <div>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:24px;">
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">总分析次数</div>
        <div style="font-size:28px;font-weight:bold;color:#58a6ff;margin-top:8px;">{{ stats.total }}</div>
      </el-card>
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">平均收益率</div>
        <div style="font-size:28px;font-weight:bold;color:#3fb950;margin-top:8px;">{{ stats.avgReturn }}%</div>
      </el-card>
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">夏普比率</div>
        <div style="font-size:28px;font-weight:bold;color:#f0883e;margin-top:8px;">{{ stats.sharpe }}</div>
      </el-card>
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">运行中任务</div>
        <div style="font-size:28px;font-weight:bold;color:#f85149;margin-top:8px;">{{ stats.running }}</div>
      </el-card>
    </div>

    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-weight:bold;">最近分析</span>
          <el-button text type="primary" @click="router.push('/history')">查看全部 →</el-button>
        </div>
      </template>
      <el-table :data="tasks" style="background:transparent;" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',borderColor:'#30363d',color:'#c9d1d9'}">
        <el-table-column prop="ticker" label="股票" width="100">
          <template #default="{ row }">
            <span style="font-weight:bold;">{{ row.ticker }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="analysis_date" label="日期" width="120" />
        <el-table-column prop="signal" label="信号" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.signal" :color="signalColor(row.signal)" style="border:none;color:white;" size="small">{{ row.signal }}</el-tag>
            <span v-else style="color:#484f58;">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="return_pct" label="收益率" width="100">
          <template #default="{ row }">
            <span :style="{color: row.return_pct > 0 ? '#3fb950' : row.return_pct < 0 ? '#f85149' : '#8b949e'}">
              {{ row.return_pct != null ? `${row.return_pct > 0 ? '+' : ''}${row.return_pct}%` : '—' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusColor(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="router.push(`/analysis/${row.id}/report`)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
```

- [ ] **Step 2: 验证仪表盘**

```bash
npm run dev
# 登录后应看到统计卡片和分析列表
```

- [ ] **Step 3: Commit**

```bash
git add web/frontend/src/views/Dashboard.vue
git commit -m "feat(web): dashboard with stats cards and recent analyses table"
```

---

### Task 9: 新建分析表单

**Files:**
- Modify: `web/frontend/src/views/NewAnalysis.vue`

- [ ] **Step 1: 实现新建分析表单**

Modify `web/frontend/src/views/NewAnalysis.vue`:
```vue
<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const router = useRouter()
const loading = ref(false)

const form = reactive({
  ticker: '',
  analysis_date: new Date().toISOString().slice(0, 10),
  output_language: 'Chinese',
  analysts: ['market', 'social', 'news', 'fundamentals'],
  llm_provider: 'openai',
  deep_think_llm: 'gpt-5.4',
  quick_think_llm: 'gpt-5.4-mini',
  max_debate_rounds: 3,
  max_risk_discuss_rounds: 3,
  data_vendors: {
    core_stock_apis: 'yfinance',
    technical_indicators: 'yfinance',
    fundamental_data: 'yfinance',
    news_data: 'yfinance',
  },
  checkpoint_enabled: false,
  agent_prompt_language: 'Chinese',
})

const analystOptions = [
  { value: 'market', label: '技术分析师', desc: '技术指标、价格形态、交易量', icon: '📈' },
  { value: 'social', label: '情绪分析师', desc: '社交媒体、新闻情绪', icon: '💬' },
  { value: 'news', label: '新闻分析师', desc: '宏观新闻、公司公告、内部交易', icon: '📰' },
  { value: 'fundamentals', label: '基本面分析师', desc: '财务报表、现金流、估值', icon: '📊' },
]

const providerOptions = [
  { value: 'openai', label: 'OpenAI' },
  { value: 'anthropic', label: 'Anthropic' },
  { value: 'google', label: 'Google' },
  { value: 'xai', label: 'xAI' },
  { value: 'deepseek', label: 'DeepSeek' },
  { value: 'qwen', label: '通义千问' },
  { value: 'glm', label: '智谱 GLM' },
  { value: 'openrouter', label: 'OpenRouter' },
  { value: 'azure', label: 'Azure OpenAI' },
  { value: 'ollama', label: 'Ollama' },
]

const models = ref<Record<string, any>>({})
onMounted(async () => {
  try {
    const { data } = await api.get(`/config/models/${form.llm_provider}`)
    models.value = data
  } catch {}
})

async function onProviderChange() {
  try {
    const { data } = await api.get(`/config/models/${form.llm_provider}`)
    models.value = data
    if (data.quick?.length) form.quick_think_llm = data.quick[0][1]
    if (data.deep?.length) form.deep_think_llm = data.deep[0][1]
  } catch {}
}

async function handleSubmit() {
  if (!form.ticker.trim()) {
    ElMessage.warning('请输入股票代码')
    return
  }
  loading.value = true
  try {
    const { data } = await api.post('/analysis', form)
    ElMessage.success('分析任务已创建')
    router.push(`/analysis/${data.id}/monitor`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div style="max-width:900px;">
    <!-- ① 基础信息 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">① 基础信息</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="股票代码">
              <el-input v-model="form.ticker" placeholder="例如: AAPL, 7203.T, 0700.HK" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="分析日期">
              <el-date-picker v-model="form.analysis_date" type="date" value-format="YYYY-MM-DD" style="width:100%;" :disabled-date="(d: Date) => d > new Date()" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="输出语言">
              <el-select v-model="form.output_language" style="width:100%;">
                <el-option label="中文" value="Chinese" />
                <el-option label="English" value="English" />
                <el-option label="日本語" value="Japanese" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- ② 分析师团队 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">② 分析师团队</span></template>
      <el-checkbox-group v-model="form.analysts">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
          <el-checkbox v-for="opt in analystOptions" :key="opt.value" :value="opt.value" border style="margin:0;height:auto;background:#0d1117;border-color:#30363d;padding:12px;">
            <div>
              <div style="font-weight:bold;">{{ opt.icon }} {{ opt.label }}</div>
              <div style="font-size:12px;color:#8b949e;">{{ opt.desc }}</div>
            </div>
          </el-checkbox>
        </div>
      </el-checkbox-group>
    </el-card>

    <!-- ③ LLM 模型配置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">③ LLM 模型配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="LLM 提供商">
              <el-select v-model="form.llm_provider" style="width:100%;" @change="onProviderChange">
                <el-option v-for="p in providerOptions" :key="p.value" :label="p.label" :value="p.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="推理深度">
              <el-select v-model="form.max_debate_rounds" style="width:100%;">
                <el-option label="浅层 — 快速分析" :value="1" />
                <el-option label="中等 — 平衡速度与深度" :value="3" />
                <el-option label="深层 — 全面深入研究" :value="5" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="快速思考模型">
              <el-select v-model="form.quick_think_llm" style="width:100%;">
                <el-option v-for="m in (models.quick || [])" :key="m[1]" :label="m[0]" :value="m[1]" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="深度思考模型">
              <el-select v-model="form.deep_think_llm" style="width:100%;">
                <el-option v-for="m in (models.deep || [])" :key="m[1]" :label="m[0]" :value="m[1]" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- ④ 高级配置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">④ 高级配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="辩论轮数">
              <el-input-number v-model="form.max_debate_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="风控讨论轮数">
              <el-input-number v-model="form.max_risk_discuss_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="Agent Prompt 语言">
              <el-select v-model="form.agent_prompt_language" style="width:100%;">
                <el-option label="中文" value="Chinese" />
                <el-option label="English（推理更准）" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="股票数据源">
              <el-select v-model="form.data_vendors.core_stock_apis" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新闻数据源">
              <el-select v-model="form.data_vendors.news_data" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-checkbox v-model="form.checkpoint_enabled">启用断点恢复（崩溃后可从上次成功的步骤继续）</el-checkbox>
      </el-form>
    </el-card>

    <!-- 操作按钮 -->
    <div style="display:flex;justify-content:flex-end;gap:12px;">
      <el-button>保存为模板</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit" size="large">
        🚀 开始分析
      </el-button>
    </div>
  </div>
</template>
```

- [ ] **Step 2: Commit**

```bash
git add web/frontend/src/views/NewAnalysis.vue
git commit -m "feat(web): new analysis form with all configuration options"
```

---

### Task 10: 实时监控页面

**Files:**
- Modify: `web/frontend/src/views/Monitor.vue`

- [ ] **Step 1: 实现实时监控**

Modify `web/frontend/src/views/Monitor.vue`:
```vue
<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const taskId = route.params.id
const connected = ref(false)
const activeTab = ref('messages')

const agentTeams = ref([
  { name: '分析师团队', agents: [
    { name: '技术分析师', status: 'pending' },
    { name: '情绪分析师', status: 'pending' },
    { name: '新闻分析师', status: 'pending' },
    { name: '基本面分析师', status: 'pending' },
  ]},
  { name: '研究团队', agents: [
    { name: '多头研究员', status: 'pending' },
    { name: '空头研究员', status: 'pending' },
    { name: '研究经理', status: 'pending' },
  ]},
  { name: '交易团队', agents: [{ name: '交易员', status: 'pending' }] },
  { name: '风控团队', agents: [
    { name: '激进分析师', status: 'pending' },
    { name: '保守分析师', status: 'pending' },
    { name: '中性分析师', status: 'pending' },
  ]},
  { name: '投资组合管理', agents: [{ name: '投资组合经理', status: 'pending' }] },
])

const messages = ref<any[]>([])
const stats = ref({ llm_calls: 0, tool_calls: 0, tokens_in: 0, tokens_out: 0 })
const currentReport = ref('')
const completedCount = ref(0)
const totalAgents = ref(11)
const elapsed = ref('00:00')
let ws: WebSocket | null = null
let startTime = 0
let timer: any = null

function updateElapsed() {
  const s = Math.floor((Date.now() - startTime) / 1000)
  elapsed.value = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}

function updateAgentStatus(agentName: string, status: string) {
  for (const team of agentTeams.value) {
    const agent = team.agents.find(a => a.name === agentName)
    if (agent) {
      agent.status = status
      break
    }
  }
  completedCount.value = agentTeams.value.reduce(
    (sum, team) => sum + team.agents.filter(a => a.status === 'completed').length, 0
  )
}

onMounted(() => {
  startTime = Date.now()
  timer = setInterval(updateElapsed, 1000)

  const wsUrl = `ws://${window.location.host}/ws/analysis/${taskId}`
  ws = new WebSocket(wsUrl)
  ws.onopen = () => { connected.value = true }
  ws.onclose = () => { connected.value = false }
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    switch (data.type) {
      case 'agent_status':
        updateAgentStatus(data.agent, data.status)
        break
      case 'message':
        messages.value.unshift({ ...data, timestamp: data.timestamp || new Date().toLocaleTimeString() })
        break
      case 'tool_call':
        messages.value.unshift({ type: 'tool_call', msg_type: '工具', content: `${data.tool_name}(${JSON.stringify(data.args).slice(0, 80)})`, timestamp: data.timestamp || new Date().toLocaleTimeString() })
        break
      case 'report_update':
        currentReport.value = data.content
        break
      case 'stats':
        stats.value = data
        break
      case 'completed':
        clearInterval(timer)
        break
    }
  }
})

onUnmounted(() => {
  ws?.close()
  clearInterval(timer)
})

const statusIcon = (s: string) => {
  if (s === 'completed') return '✅'
  if (s === 'in_progress') return '⏳'
  return '○'
}
const statusColor = (s: string) => {
  if (s === 'completed') return '#3fb950'
  if (s === 'in_progress') return '#f0883e'
  return '#484f58'
}
</script>

<template>
  <div style="display:flex;gap:16px;height:calc(100vh - 140px);">
    <!-- 左侧：Agent 状态 -->
    <div style="width:280px;background:#161b22;border:1px solid #30363d;border-radius:8px;overflow-y:auto;">
      <div style="padding:12px;border-bottom:1px solid #30363d;">
        <div style="display:flex;justify-content:space-between;margin-bottom:8px;">
          <span style="color:#8b949e;">整体进度</span>
          <span style="color:#58a6ff;">{{ completedCount }}/{{ totalAgents }}</span>
        </div>
        <el-progress :percentage="Math.round(completedCount / totalAgents * 100)" :stroke-width="6" />
      </div>
      <div v-for="team in agentTeams" :key="team.name" style="padding:8px 12px;border-bottom:1px solid #21262d;">
        <div style="color:#8b949e;font-size:11px;margin-bottom:6px;">{{ team.name }}</div>
        <div v-for="agent in team.agents" :key="agent.name" style="display:flex;align-items:center;gap:8px;padding:4px 0;font-size:13px;">
          <span>{{ statusIcon(agent.status) }}</span>
          <span :style="{color: statusColor(agent.status)}">{{ agent.name }}</span>
          <span v-if="agent.status === 'in_progress'" style="margin-left:auto;">
            <el-icon class="is-loading" style="color:#f0883e;"><Loading /></el-icon>
          </span>
          <span v-if="agent.status === 'completed'" style="margin-left:auto;color:#3fb950;font-size:11px;">完成</span>
        </div>
      </div>
      <div style="padding:12px;border-top:1px solid #30363d;display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:11px;">
        <div><span style="color:#8b949e;">LLM:</span> <span style="color:#58a6ff;">{{ stats.llm_calls }}</span></div>
        <div><span style="color:#8b949e;">工具:</span> <span style="color:#58a6ff;">{{ stats.tool_calls }}</span></div>
        <div><span style="color:#8b949e;">入:</span> <span style="color:#58a6ff;">{{ (stats.tokens_in / 1000).toFixed(1) }}k</span></div>
        <div><span style="color:#8b949e;">出:</span> <span style="color:#58a6ff;">{{ (stats.tokens_out / 1000).toFixed(1) }}k</span></div>
      </div>
    </div>

    <!-- 右侧：消息 + 报告 -->
    <div style="flex:1;background:#161b22;border:1px solid #30363d;border-radius:8px;display:flex;flex-direction:column;">
      <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 16px;border-bottom:1px solid #30363d;">
        <div style="display:flex;gap:16px;">
          <span :style="{color: activeTab === 'messages' ? '#58a6ff' : '#8b949e', cursor:'pointer', borderBottom: activeTab === 'messages' ? '2px solid #58a6ff' : 'none', paddingBottom: '4px'}" @click="activeTab='messages'">消息流</span>
          <span :style="{color: activeTab === 'report' ? '#58a6ff' : '#8b949e', cursor:'pointer', borderBottom: activeTab === 'report' ? '2px solid #58a6ff' : 'none', paddingBottom: '4px'}" @click="activeTab='report'">当前报告</span>
        </div>
        <div style="display:flex;gap:12px;align-items:center;font-size:12px;">
          <span :style="{color: connected ? '#3fb950' : '#f85149'}">● {{ connected ? '已连接' : '断开' }}</span>
          <span style="color:#8b949e;">⏱ {{ elapsed }}</span>
        </div>
      </div>
      <div style="flex:1;overflow-y:auto;padding:12px;">
        <template v-if="activeTab === 'messages'">
          <div v-for="(msg, i) in messages" :key="i" style="margin-bottom:8px;padding:8px;background:#0d1117;border-radius:6px;border-left:3px solid #30363d;">
            <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
              <span style="font-size:12px;color:#8b949e;">{{ msg.msg_type || '消息' }}</span>
              <span style="font-size:11px;color:#484f58;">{{ msg.timestamp }}</span>
            </div>
            <div style="font-size:13px;color:#c9d1d9;word-break:break-all;">{{ msg.content }}</div>
          </div>
          <div v-if="!messages.length" style="text-align:center;color:#484f58;padding:40px;">等待消息...</div>
        </template>
        <template v-else>
          <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;">{{ currentReport || '等待报告...' }}</div>
        </template>
      </div>
    </div>
  </div>
</template>
```

- [ ] **Step 2: Commit**

```bash
git add web/frontend/src/views/Monitor.vue
git commit -m "feat(web): real-time monitor with WebSocket agent status and message stream"
```

---

## Phase 4: 高级页面

### Task 11: 分析报告页面（含 K 线图）

**Files:**
- Modify: `web/frontend/src/views/Report.vue`

- [ ] **Step 1: 实现报告页面**

This is a large component. Create `web/frontend/src/views/Report.vue` with:
- Signal summary cards (top)
- K-line chart using ECharts (left)
- Technical indicators panel (left)
- Decision flow timeline (right)
- Report tabs (bottom)

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import api from '../api'

const route = useRoute()
const taskId = route.params.id
const report = ref<any>(null)
const klineData = ref<any>(null)
const activeReportTab = ref('market')
const loading = ref(true)

onMounted(async () => {
  try {
    const { data } = await api.get(`/reports/${taskId}`)
    report.value = data
    // Fetch K-line data
    const { data: kl } = await api.get(`/stock/${data.ticker}/kline`, { params: { period: '3mo' } })
    klineData.value = kl
    renderKline(kl)
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})

function renderKline(data: any) {
  const chart = echarts.init(document.getElementById('kline-chart')!)
  const option = {
    backgroundColor: '#0d1117',
    xAxis: { type: 'category', data: data.dates, axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
    yAxis: { type: 'value', axisLine: { lineStyle: { color: '#30363d' } }, splitLine: { lineStyle: { color: '#21262d' } }, axisLabel: { color: '#8b949e' } },
    series: [{ type: 'candlestick', data: data.ohlc, itemStyle: { color: '#3fb950', color0: '#f85149', borderColor: '#3fb950', borderColor0: '#f85149' } }],
    tooltip: { trigger: 'axis' },
  }
  chart.setOption(option)
  window.addEventListener('resize', () => chart.resize())
}

const signalMap: Record<string, { text: string; color: string }> = {
  Buy: { text: '买入', color: '#3fb950' },
  Overweight: { text: '增持', color: '#58a6ff' },
  Hold: { text: '持有', color: '#f0883e' },
  Underweight: { text: '减持', color: '#f85149' },
  Sell: { text: '卖出', color: '#f85149' },
}
</script>

<template>
  <div v-loading="loading">
    <template v-if="report">
      <!-- 信号摘要 -->
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-bottom:16px;">
        <el-card v-for="item in [
          { label: '信号', value: signalMap[report.signal]?.text || report.signal, color: signalMap[report.signal]?.color },
        ]" :key="item.label" shadow="never" style="background:#161b22;border:1px solid #30363d;text-align:center;">
          <div style="color:#8b949e;font-size:12px;">{{ item.label }}</div>
          <div style="font-size:22px;font-weight:bold;margin-top:8px;" :style="{color: item.color}">{{ item.value }}</div>
        </el-card>
      </div>

      <div style="display:flex;gap:16px;">
        <!-- 左侧：K线图 -->
        <div style="flex:2;">
          <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
            <div id="kline-chart" style="height:300px;"></div>
          </el-card>
        </div>
        <!-- 右侧：投资论点 -->
        <div style="flex:1;">
          <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
            <template #header><span style="font-weight:bold;">投资论点</span></template>
            <div v-if="report.final_decision" style="font-size:13px;color:#8b949e;line-height:1.8;white-space:pre-wrap;">{{ report.final_decision.slice(0, 500) }}...</div>
          </el-card>
        </div>
      </div>

      <!-- 报告 Tab -->
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-top:16px;">
        <el-tabs v-model="activeReportTab">
          <el-tab-pane label="技术分析" name="market">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;">{{ report.market_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="情绪分析" name="sentiment">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;">{{ report.sentiment_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="新闻分析" name="news">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;">{{ report.news_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="基本面分析" name="fundamentals">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;">{{ report.fundamentals_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="多空辩论" name="debate">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;">{{ report.investment_plan || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="风控讨论" name="risk">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;">{{ report.risk_debate || '暂无数据' }}</div>
          </el-tab-pane>
        </el-tabs>
      </el-card>
    </template>
  </div>
</template>
```

- [ ] **Step 2: Commit**

```bash
git add web/frontend/src/views/Report.vue
git commit -m "feat(web): analysis report page with K-line chart and report tabs"
```

---

### Task 12: 历史 + 对比 + 配置 + 用户管理页面

**Files:**
- Modify: `web/frontend/src/views/History.vue`
- Modify: `web/frontend/src/views/Compare.vue`
- Modify: `web/frontend/src/views/SystemConfig.vue`
- Modify: `web/frontend/src/views/UserManage.vue`

- [ ] **Step 1: 实现历史页面**

Modify `web/frontend/src/views/History.vue`:
```vue
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const tasks = ref<any[]>([])
const viewMode = ref<'stock' | 'timeline'>('stock')
const search = ref('')
const signalFilter = ref('')

onMounted(async () => {
  const { data } = await api.get('/analysis')
  tasks.value = data
})

const grouped = computed(() => {
  const map: Record<string, any[]> = {}
  for (const t of tasks.value) {
    if (!map[t.ticker]) map[t.ticker] = []
    map[t.ticker].push(t)
  }
  return Object.entries(map).map(([ticker, items]) => ({
    ticker,
    count: items.length,
    latest: items[0],
    items,
  })).filter(g => !search.value || g.ticker.includes(search.value.toUpperCase()))
})

const filtered = computed(() => {
  return tasks.value.filter(t =>
    (!search.value || t.ticker.includes(search.value.toUpperCase())) &&
    (!signalFilter.value || t.signal === signalFilter.value)
  )
})

const signalColor = (s: string) => {
  const m: Record<string, string> = { Buy: '#3fb950', Overweight: '#58a6ff', Hold: '#f0883e', Underweight: '#f85149', Sell: '#f85149' }
  return m[s] || '#8b949e'
}
</script>

<template>
  <div>
    <div style="display:flex;gap:12px;margin-bottom:16px;">
      <el-input v-model="search" placeholder="搜索股票代码..." prefix-icon="Search" style="width:300px;" />
      <el-select v-model="signalFilter" placeholder="筛选信号" clearable style="width:150px;">
        <el-option label="买入" value="Buy" /><el-option label="增持" value="Overweight" />
        <el-option label="持有" value="Hold" /><el-option label="卖出" value="Sell" />
      </el-select>
      <el-radio-group v-model="viewMode" style="margin-left:auto;">
        <el-radio-button value="stock">按股票</el-radio-button>
        <el-radio-button value="timeline">时间线</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 按股票浏览 -->
    <template v-if="viewMode === 'stock'">
      <el-card v-for="g in grouped" :key="g.ticker" shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:12px;cursor:pointer;" @click="router.push(`/analysis/${g.latest.id}/report`)">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div>
            <span style="font-weight:bold;font-size:16px;">{{ g.ticker }}</span>
            <span style="color:#8b949e;margin-left:12px;">{{ g.count }} 次分析</span>
          </div>
          <el-tag v-if="g.latest.signal" :color="signalColor(g.latest.signal)" style="border:none;color:white;">{{ g.latest.signal }}</el-tag>
        </div>
        <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;">
          <el-tag v-for="item in g.items.slice(0, 5)" :key="item.id" size="small" style="background:#0d1117;border-color:#30363d;color:#c9d1d9;">
            {{ item.analysis_date }} {{ item.signal || '—' }} {{ item.return_pct != null ? `${item.return_pct > 0 ? '+' : ''}${item.return_pct}%` : '' }}
          </el-tag>
        </div>
      </el-card>
    </template>

    <!-- 时间线 -->
    <template v-else>
      <el-table :data="filtered" style="background:transparent;" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',borderColor:'#30363d',color:'#c9d1d9'}">
        <el-table-column prop="ticker" label="股票" width="100"><template #default="{row}"><span style="font-weight:bold;">{{ row.ticker }}</span></template></el-table-column>
        <el-table-column prop="analysis_date" label="日期" width="120" />
        <el-table-column prop="signal" label="信号" width="100"><template #default="{row}"><el-tag v-if="row.signal" :color="signalColor(row.signal)" style="border:none;color:white;" size="small">{{ row.signal }}</el-tag></template></el-table-column>
        <el-table-column prop="return_pct" label="收益率" width="100"><template #default="{row}"><span :style="{color: row.return_pct > 0 ? '#3fb950' : '#f85149'}">{{ row.return_pct != null ? `${row.return_pct > 0 ? '+' : ''}${row.return_pct}%` : '—' }}</span></template></el-table-column>
        <el-table-column prop="status" label="状态" width="100"><template #default="{row}"><el-tag :type="row.status === 'completed' ? 'success' : 'info'" size="small">{{ row.status }}</el-tag></template></el-table-column>
        <el-table-column label="操作" width="100"><template #default="{row}"><el-button text type="primary" size="small" @click="router.push(`/analysis/${row.id}/report`)">查看</el-button></template></el-table-column>
      </el-table>
    </template>
  </div>
</template>
```

- [ ] **Step 2: 实现对比页面**

Modify `web/frontend/src/views/Compare.vue`:
```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import api from '../api'

const tasks = ref<any[]>([])
const selected = ref<number[]>([])
const comparison = ref<any[]>([])

onMounted(async () => {
  const { data } = await api.get('/analysis')
  tasks.value = data.filter((t: any) => t.status === 'completed')
})

async function addComparison(taskId: number) {
  if (selected.value.includes(taskId)) return
  selected.value.push(taskId)
  try {
    const { data } = await api.get('/reports/compare', { params: { task_ids: selected.value.join(',') } })
    comparison.value = data
    renderChart(data)
  } catch {}
}

function renderChart(data: any[]) {
  const chart = echarts.init(document.getElementById('compare-chart')!)
  chart.setOption({
    backgroundColor: '#0d1117',
    tooltip: { trigger: 'axis' },
    legend: { data: data.map(d => d.ticker), textStyle: { color: '#8b949e' } },
    xAxis: { type: 'category', data: data.map(d => d.analysis_date), axisLabel: { color: '#8b949e' } },
    yAxis: { type: 'value', name: '收益率 %', axisLabel: { color: '#8b949e' }, splitLine: { lineStyle: { color: '#21262d' } } },
    series: data.map((d, i) => ({
      name: d.ticker,
      type: 'bar',
      data: [d.return_pct],
      itemStyle: { color: ['#3fb950', '#58a6ff', '#f0883e', '#a371f7', '#f85149'][i % 5] },
    })),
  })
}
</script>

<template>
  <div>
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="font-weight:bold;">选择要对比的分析记录</span></template>
      <el-select v-model="null" placeholder="添加分析记录..." @change="addComparison" style="width:300px;">
        <el-option v-for="t in tasks" :key="t.id" :label="`${t.ticker} - ${t.analysis_date} (${t.signal})`" :value="t.id" />
      </el-select>
    </el-card>

    <el-card v-if="comparison.length" shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <div id="compare-chart" style="height:400px;"></div>
      <el-table :data="comparison" style="margin-top:16px;" :header-cell-style="{background:'#161b22',color:'#8b949e'}" :cell-style="{background:'#161b22',color:'#c9d1d9'}">
        <el-table-column prop="ticker" label="股票" />
        <el-table-column prop="analysis_date" label="日期" />
        <el-table-column prop="signal" label="信号" />
        <el-table-column prop="return_pct" label="收益率"><template #default="{row}"><span :style="{color: row.return_pct > 0 ? '#3fb950' : '#f85149'}">{{ row.return_pct }}%</span></template></el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
```

- [ ] **Step 3: 实现系统配置页面**

Modify `web/frontend/src/views/SystemConfig.vue`:
```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'

const config = ref<Record<string, any>>({})
const loading = ref(false)

onMounted(async () => {
  try {
    const { data } = await api.get('/config')
    config.value = data
  } catch {}
})

async function saveConfig(key: string, value: any) {
  loading.value = true
  try {
    await api.put('/config', { key, value })
    ElMessage.success('配置已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div style="max-width:800px;">
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">🤖 LLM 提供商配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="默认提供商">
              <el-select v-model="config.llm_provider" style="width:100%;">
                <el-option label="OpenAI" value="openai" /><el-option label="Anthropic" value="anthropic" />
                <el-option label="DeepSeek" value="deepseek" /><el-option label="通义千问" value="qwen" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="API Key">
              <el-input v-model="config.api_key" type="password" show-password placeholder="sk-..." />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">⚙️ 系统设置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="默认输出语言">
              <el-select v-model="config.output_language" style="width:100%;">
                <el-option label="中文" value="Chinese" /><el-option label="English" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最大并发任务">
              <el-input-number v-model="config.max_concurrent" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Agent Prompt 语言">
              <el-select v-model="config.agent_prompt_language" style="width:100%;">
                <el-option label="中文" value="Chinese" /><el-option label="English（推理更准）" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <div style="text-align:right;">
      <el-button type="primary" :loading="loading" @click="saveConfig('all', config)">保存配置</el-button>
    </div>
  </div>
</template>
```

- [ ] **Step 4: 实现用户管理页面**

Modify `web/frontend/src/views/UserManage.vue`:
```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

const users = ref<any[]>([])
const dialogVisible = ref(false)
const newUser = ref({ username: '', email: '', password: '', role: 'user' })

onMounted(loadUsers)

async function loadUsers() {
  const { data } = await api.get('/users')
  users.value = data
}

async function createUser() {
  try {
    await api.post('/users', null, { params: newUser.value })
    ElMessage.success('用户创建成功')
    dialogVisible.value = false
    newUser.value = { username: '', email: '', password: '', role: 'user' }
    loadUsers()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  }
}

async function toggleStatus(userId: number) {
  try {
    await api.put(`/users/${userId}/status`)
    loadUsers()
  } catch {}
}

async function deleteUser(userId: number, username: string) {
  await ElMessageBox.confirm(`确定删除用户 ${username}？`, '确认')
  try {
    await api.delete(`/users/${userId}`)
    ElMessage.success('已删除')
    loadUsers()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;margin-bottom:16px;">
      <span style="font-weight:bold;font-size:18px;">用户管理</span>
      <el-button type="primary" @click="dialogVisible = true">+ 添加用户</el-button>
    </div>

    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <el-table :data="users" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',borderColor:'#30363d',color:'#c9d1d9'}">
        <el-table-column prop="username" label="用户名" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="role" label="角色">
          <template #default="{row}">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'primary'" size="small">{{ row.role === 'admin' ? '管理员' : '用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态">
          <template #default="{row}">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{row}">
            <el-button text type="primary" size="small" @click="toggleStatus(row.id)">{{ row.is_active ? '禁用' : '启用' }}</el-button>
            <el-button text type="danger" size="small" @click="deleteUser(row.id, row.username)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" title="添加用户" style="background:#161b22;">
      <el-form label-position="top">
        <el-form-item label="用户名"><el-input v-model="newUser.username" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="newUser.email" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="newUser.password" type="password" show-password /></el-form-item>
        <el-form-item label="角色">
          <el-select v-model="newUser.role" style="width:100%;">
            <el-option label="普通用户" value="user" /><el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createUser">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>
```

- [ ] **Step 5: Commit**

```bash
git add web/frontend/src/views/History.vue web/frontend/src/views/Compare.vue web/frontend/src/views/SystemConfig.vue web/frontend/src/views/UserManage.vue
git commit -m "feat(web): history, compare, system config, and user management pages"
```

---

## Phase 5: 集成 + Agent Prompt 中文化

### Task 13: Agent Prompt 中文化 + 最终集成

**Files:**
- Modify: `tradingagents/agents/analysts/market_analyst.py`
- Modify: `tradingagents/agents/analysts/social_media_analyst.py`
- Modify: `tradingagents/agents/analysts/news_analyst.py`
- Modify: `tradingagents/agents/analysts/fundamentals_analyst.py`
- Create: `web/backend/services/runner.py`
- Modify: `web/backend/services/analysis_service.py`

- [ ] **Step 1: 为每个 agent 添加中文 prompt**

在每个分析师 agent 文件中，在现有 prompt 附近添加中文版本。以 `market_analyst.py` 为例：

在文件顶部导入后添加：
```python
PROMPT_ZH = """你是一位专业的技术分析师。你的任务是分析股票的技术指标和价格走势。

对于给定的股票代码和日期，请：
1. 获取股票的历史价格数据
2. 计算并分析关键技术指标（如 RSI、MACD、布林带、ADX 等）
3. 识别价格形态和趋势
4. 提供技术面分析报告

报告应包括：
- 动量指标分析（RSI、MFI 等）
- 趋势指标分析（ADX、移动平均线等）
- 波动率指标分析（布林带、ATR 等）
- 成交量分析
- 综合技术面判断和建议

请用中文撰写报告。"""
```

类似地为 `social_media_analyst.py`、`news_analyst.py`、`fundamentals_analyst.py` 添加中文 prompt。

- [ ] **Step 2: 创建分析运行器**

Create `web/backend/services/runner.py`:
```python
import asyncio
import datetime
from pathlib import Path
from sqlalchemy.orm import Session

from web.backend.database import SessionLocal
from web.backend.models import AnalysisTask
from web.backend.routers.ws import broadcast_status
from tradingagents.graph.trading_graph import TradingAgentsGraph


async def run_analysis(task_id: int):
    """Run analysis in background, broadcasting status via WebSocket."""
    db = SessionLocal()
    try:
        task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
        if not task:
            return

        task.status = "running"
        db.commit()

        config = task.config
        selected_analysts = config.get("analysts", ["market", "social", "news", "fundamentals"])

        # Create WebSocket callback
        class WSCallback:
            async def on_agent_status(self, agent, status):
                await broadcast_status(task_id, {"type": "agent_status", "agent": agent, "status": status})

            async def on_message(self, msg_type, content):
                await broadcast_status(task_id, {
                    "type": "message",
                    "msg_type": msg_type,
                    "content": str(content)[:500],
                    "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
                })

            async def on_report(self, section, content):
                await broadcast_status(task_id, {"type": "report_update", "section": section, "content": content})

            async def on_complete(self, signal):
                await broadcast_status(task_id, {"type": "completed", "signal": signal})

        callback = WSCallback()

        try:
            graph = TradingAgentsGraph(
                selected_analysts,
                config=config,
                debug=False,
            )

            # Run in thread to not block event loop
            loop = asyncio.get_event_loop()
            final_state, decision = await loop.run_in_executor(
                None, lambda: graph.propagate(task.ticker, task.analysis_date)
            )

            # Update task
            task.status = "completed"
            task.signal = decision
            task.completed_at = datetime.datetime.utcnow()
            task.report_dir = str(Path(config.get("results_dir", "")) / task.ticker / task.analysis_date)
            db.commit()

            await callback.on_complete(decision)

        except Exception as e:
            task.status = "failed"
            db.commit()
            await broadcast_status(task_id, {"type": "error", "message": str(e)})

    finally:
        db.close()
```

- [ ] **Step 3: 连接分析 API 到运行器**

Modify `web/backend/routers/analysis.py`，在 `create_analysis` 函数中：
```python
import asyncio
from web.backend.services.runner import run_analysis

# 在 create_analysis 函数中，替换 TODO:
background_tasks.add_task(asyncio.create_task, run_analysis(task.id))
```

注意：`BackgroundTasks` 不直接支持 async，需要用 `asyncio.create_task` 包装。或者改用 `asyncio` 任务管理。实际实现中可能需要调整为：

```python
@router.post("", response_model=AnalysisResponse, status_code=201)
async def create_analysis(
    data: AnalysisCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = create_task(db, current_user.id, data)
    asyncio.create_task(run_analysis(task.id))
    return task
```

- [ ] **Step 4: 端到端测试**

```bash
# 启动后端
python -m uvicorn web.backend.main:app --port 8000

# 启动前端
cd web/frontend && npm run dev

# 浏览器打开 http://localhost:5173
# 1. 注册/登录
# 2. 创建分析任务
# 3. 观察实时监控页面
# 4. 完成后查看报告
```

- [ ] **Step 5: Commit**

```bash
git add tradingagents/agents/ web/backend/services/runner.py web/backend/routers/analysis.py
git commit -m "feat(web): agent prompt localization and analysis runner integration"
```

---

## 实施计划总结

| 阶段 | 任务 | 内容 |
|------|------|------|
| Phase 1 | Task 1-5 | 后端基础：脚手架、数据库、认证、API、WebSocket |
| Phase 2 | Task 6-7 | 前端框架：Vue 项目、路由、布局、i18n、登录 |
| Phase 3 | Task 8-10 | 核心页面：仪表盘、新建分析、实时监控 |
| Phase 4 | Task 11-12 | 高级页面：报告(K线图)、历史、对比、配置、用户管理 |
| Phase 5 | Task 13 | 集成：Agent Prompt 中文化、分析运行器、端到端测试 |
