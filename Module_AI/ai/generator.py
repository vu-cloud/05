"""Orchestrate template selection and model generation."""
import unicodedata

from ai.client import ModelClient, validate_token_limit
from ai.prompt_templates import build_messages
from ai.schemas import DraftContext

ALLOWED_TEMPLATES = {"meeting_recap", "quote_follow_up", "service_progress"}


async def generate_draft(
    template_type: str,
    context: DraftContext,
    client=None,
) -> str:
    """Generate a Vietnamese draft for the given template and context.

    Args:
        template_type: One of ``meeting_recap``, ``quote_follow_up``,
                       ``service_progress``.
        context: Validated :class:`DraftContext` with *only* recipient-
                 disclosable facts populated. The Backend/policy layer must
                 filter internal-only data before calling this function.
        client: Optional pre-built :class:`ModelClient` or test stub with an
                async ``generate(messages)`` method. When *None*, a real
                :class:`ModelClient` is created from environment settings.

    Returns:
        NFC-normalised Vietnamese draft string, ready for staff review.

    Raises:
        ValueError: If *template_type* is not in ``ALLOWED_TEMPLATES``.
        TokenLimitExceededError: If total input tokens exceed 6,000 tokens.
        AIConfigurationError: If credentials are missing.
        AIProviderError: If the model call fails.
    """
    if template_type not in ALLOWED_TEMPLATES:
        raise ValueError(f"Unsupported template_type: {template_type!r}")

    # In production, the Backend/policy layer must filter context before this.
    messages = build_messages(template_type, context.model_dump(exclude_none=True))

    # Reject request immediately if total input tokens exceed 6,000
    validate_token_limit(messages)

    model_client = client if client is not None else ModelClient()
    result = await model_client.generate(messages)

    # Guarantee NFC output regardless of which client implementation is used.
    # This is the final safety net for Vietnamese diacritic rendering on Windows.
    return unicodedata.normalize("NFC", result)


