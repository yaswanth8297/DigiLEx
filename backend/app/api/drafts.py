"""Template-based legal draft generation endpoints (FR20)."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user, get_llm
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import ai_rate_limiter
from app.models import User
from app.schemas.analysis import OutputLanguage
from app.schemas.drafts import DraftRequest, DraftResponse, DraftTemplateInfo
from app.services.analysis import normalize_output_language
from app.services.drafts import generate_draft, list_draft_templates
from app.services.llm import LLMError, LLMProvider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/drafts", tags=["drafts"])


@router.get("/templates", response_model=list[DraftTemplateInfo])
def get_draft_templates(
    lang: Annotated[OutputLanguage, Query()] = "en",
) -> list[DraftTemplateInfo]:
    """Return available draft templates and guided questions in English or Telugu."""
    return list_draft_templates(lang)


@router.post("", response_model=DraftResponse)
def create_draft(
    payload: DraftRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    llm_provider: Annotated[LLMProvider, Depends(get_llm)],
) -> DraftResponse:
    """Generate an editable draft from a template and user answers with disclaimer."""
    allowed, retry_after = ai_rate_limiter.check_and_record(
        key=f"ai:{current_user.id}",
        limit=settings.ai_rate_limit_per_minute,
        window_seconds=60.0,
    )
    if not allowed:
        raise AppError(
            status_code=429,
            code="RATE_LIMITED",
            message=f"Too many AI requests. Please retry in {retry_after} seconds.",
        )
    if not llm_provider.is_enabled:
        raise AppError(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="Draft generation is unavailable because no LLM provider is configured",
        )
    target_lang = normalize_output_language(payload.lang, fallback=current_user.language)
    try:
        return generate_draft(
            template_id=payload.template,
            answers=payload.answers,
            output_language=target_lang,
            llm_provider=llm_provider,
        )
    except LLMError as exc:
        logger.error("Draft generation failed: %s", type(exc).__name__)
        raise AppError(
            status_code=502,
            code="LLM_ERROR",
            message="Could not generate draft right now. Please retry shortly.",
        ) from exc
