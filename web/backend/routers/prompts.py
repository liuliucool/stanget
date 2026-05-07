import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_admin
from ..database import get_db
from ..models import AgentPrompt, User
from ..schemas import PromptUpdate, PromptResponse

from tradingagents.agents.utils.prompt_defaults import (
    ALL_AGENT_KEYS,
    get_default_prompt,
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ---------------------------------------------------------------------------
# GET /api/prompts — List all global default prompts
# ---------------------------------------------------------------------------
@router.get("", response_model=list[PromptResponse])
def list_prompts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all global default prompts (user_id IS NULL)."""
    rows = (
        db.query(AgentPrompt)
        .filter(AgentPrompt.user_id.is_(None))
        .order_by(AgentPrompt.agent_key, AgentPrompt.language)
        .all()
    )
    return rows


# ---------------------------------------------------------------------------
# GET /api/prompts/{agent_key} — Get prompts for a specific agent
# ---------------------------------------------------------------------------
@router.get("/{agent_key}", response_model=dict)
def get_agent_prompts(
    agent_key: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return both zh and en prompts for *agent_key*.

    If a user-specific override exists, it takes priority over the global
    default.  If nothing is stored in the DB, the code-level default is
    returned.
    """
    if agent_key not in ALL_AGENT_KEYS:
        raise HTTPException(status_code=404, detail=f"未知的 agent_key: {agent_key}")

    result = {}
    for lang in ("zh", "en"):
        # User-specific override
        user_row = (
            db.query(AgentPrompt)
            .filter(
                AgentPrompt.agent_key == agent_key,
                AgentPrompt.language == lang,
                AgentPrompt.user_id == current_user.id,
            )
            .first()
        )
        if user_row:
            result[lang] = PromptResponse.model_validate(user_row).model_dump()
            result[lang]["source"] = "user"
            continue

        # Global default
        global_row = (
            db.query(AgentPrompt)
            .filter(
                AgentPrompt.agent_key == agent_key,
                AgentPrompt.language == lang,
                AgentPrompt.user_id.is_(None),
            )
            .first()
        )
        if global_row:
            result[lang] = PromptResponse.model_validate(global_row).model_dump()
            result[lang]["source"] = "global"
            continue

        # Code-level default (not in DB yet)
        try:
            code_default = get_default_prompt(agent_key, lang)
        except KeyError:
            code_default = ""
        result[lang] = {
            "id": None,
            "agent_key": agent_key,
            "language": lang,
            "prompt_content": code_default,
            "user_id": None,
            "updated_at": None,
            "source": "code_default",
        }

    return result


# ---------------------------------------------------------------------------
# PUT /api/prompts/{agent_key} — Update a global default prompt (admin only)
# ---------------------------------------------------------------------------
@router.put("/{agent_key}", response_model=PromptResponse)
def update_global_prompt(
    agent_key: str,
    data: PromptUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin updates the global default prompt for *agent_key*."""
    if agent_key not in ALL_AGENT_KEYS:
        raise HTTPException(status_code=404, detail=f"未知的 agent_key: {agent_key}")
    if data.language not in ("zh", "en"):
        raise HTTPException(status_code=400, detail="language 必须是 'zh' 或 'en'")

    row = (
        db.query(AgentPrompt)
        .filter(
            AgentPrompt.agent_key == agent_key,
            AgentPrompt.language == data.language,
            AgentPrompt.user_id.is_(None),
        )
        .first()
    )
    if row:
        row.prompt_content = data.prompt_content
    else:
        row = AgentPrompt(
            agent_key=agent_key,
            language=data.language,
            prompt_content=data.prompt_content,
            user_id=None,
        )
        db.add(row)

    db.commit()
    db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# PUT /api/prompts/{agent_key}/user — Update user's custom prompt
# ---------------------------------------------------------------------------
@router.put("/{agent_key}/user", response_model=PromptResponse)
def update_user_prompt(
    agent_key: str,
    data: PromptUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Any authenticated user creates/updates their custom prompt."""
    if agent_key not in ALL_AGENT_KEYS:
        raise HTTPException(status_code=404, detail=f"未知的 agent_key: {agent_key}")
    if data.language not in ("zh", "en"):
        raise HTTPException(status_code=400, detail="language 必须是 'zh' 或 'en'")

    row = (
        db.query(AgentPrompt)
        .filter(
            AgentPrompt.agent_key == agent_key,
            AgentPrompt.language == data.language,
            AgentPrompt.user_id == current_user.id,
        )
        .first()
    )
    if row:
        row.prompt_content = data.prompt_content
    else:
        row = AgentPrompt(
            agent_key=agent_key,
            language=data.language,
            prompt_content=data.prompt_content,
            user_id=current_user.id,
        )
        db.add(row)

    db.commit()
    db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# DELETE /api/prompts/{agent_key}/user — Delete user's custom prompt
# ---------------------------------------------------------------------------
@router.delete("/{agent_key}/user")
def delete_user_prompt(
    agent_key: str,
    language: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete the current user's custom prompt, restoring to default."""
    if agent_key not in ALL_AGENT_KEYS:
        raise HTTPException(status_code=404, detail=f"未知的 agent_key: {agent_key}")
    if language not in ("zh", "en"):
        raise HTTPException(status_code=400, detail="language 必须是 'zh' 或 'en'")

    row = (
        db.query(AgentPrompt)
        .filter(
            AgentPrompt.agent_key == agent_key,
            AgentPrompt.language == language,
            AgentPrompt.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="未找到自定义 prompt")

    db.delete(row)
    db.commit()
    return {"message": "已删除自定义 prompt，恢复为默认值"}


# ---------------------------------------------------------------------------
# POST /api/prompts/reset-all — Reset all prompts to code defaults (admin only)
# ---------------------------------------------------------------------------
@router.post("/reset-all")
def reset_all_prompts(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete all global default prompts and re-seed from code defaults."""
    # Delete all global defaults (user_id IS NULL)
    deleted = (
        db.query(AgentPrompt)
        .filter(AgentPrompt.user_id.is_(None))
        .delete(synchronize_session=False)
    )

    # Re-seed from code defaults
    seeded = 0
    for agent_key in ALL_AGENT_KEYS:
        for lang in ("zh", "en"):
            try:
                content = get_default_prompt(agent_key, lang)
            except KeyError:
                continue
            db.add(AgentPrompt(
                agent_key=agent_key,
                language=lang,
                prompt_content=content,
                user_id=None,
            ))
            seeded += 1

    db.commit()
    return {"message": f"已重置所有 prompt（删除 {deleted} 条，重新写入 {seeded} 条）"}
