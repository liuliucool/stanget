# -*- coding: utf-8 -*-
"""Seed default agent prompts into the database on startup."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from tradingagents.agents.utils.prompt_defaults import ALL_AGENT_KEYS, get_default_prompt
from web.backend.models import AgentPrompt

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

_LANGUAGES = ("zh", "en")


def seed_default_prompts(session: Session) -> None:
    """Insert global default prompts for every agent key and language.

    For each ``(agent_key, language)`` pair, a row with ``user_id IS NULL``
    is inserted **only if** one does not already exist.  This makes the
    function idempotent -- calling it multiple times will never create
    duplicates.

    Parameters
    ----------
    session:
        An open SQLAlchemy session.  The caller is responsible for
        committing and closing it.
    """
    created = 0
    for agent_key in ALL_AGENT_KEYS:
        for lang in _LANGUAGES:
            exists = (
                session.query(AgentPrompt)
                .filter(
                    AgentPrompt.agent_key == agent_key,
                    AgentPrompt.language == lang,
                    AgentPrompt.user_id.is_(None),
                )
                .first()
            )
            if exists is not None:
                continue

            prompt_content = get_default_prompt(agent_key, lang)
            session.add(
                AgentPrompt(
                    agent_key=agent_key,
                    language=lang,
                    prompt_content=prompt_content,
                    user_id=None,
                )
            )
            created += 1

    if created:
        session.commit()
        logger.info("Seeded %d default agent prompts", created)
    else:
        logger.debug("All default prompts already present -- nothing to seed")
