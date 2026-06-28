from langchain_openai import ChatOpenAI

from app.core.config import Settings, settings
from app.core.errors import AppConfigError
from app.schemas.travel import UserApiSettings


SUPPORTED_AI_PROVIDERS = {"deepseek", "nvidia", "openai"}


def create_chat_model(
    config: Settings = settings,
    user_settings: UserApiSettings | None = None,
) -> ChatOpenAI:
    provider = (user_settings.ai_provider if user_settings and user_settings.ai_provider else config.ai_provider)
    provider = provider.lower().strip()
    if provider not in SUPPORTED_AI_PROVIDERS:
        supported = ", ".join(sorted(SUPPORTED_AI_PROVIDERS))
        raise AppConfigError(f"Unsupported AI_PROVIDER '{config.ai_provider}'. Use one of: {supported}.")

    api_key = user_settings.ai_api_key if user_settings and user_settings.ai_api_key else None
    api_key = api_key or config.ai_api_key or (config.openai_api_key if provider == "openai" else None)
    model = user_settings.ai_model if user_settings and user_settings.ai_model else None
    model = model or config.ai_model or (config.openai_model if provider == "openai" else None)
    base_url = user_settings.ai_base_url if user_settings and user_settings.ai_base_url else config.ai_base_url
    if not api_key:
        raise AppConfigError(f"AI_API_KEY is required for AI_PROVIDER '{provider}'.")
    if not model:
        raise AppConfigError(f"AI_MODEL is required for AI_PROVIDER '{provider}'.")

    kwargs: dict[str, object] = {
        "api_key": api_key,
        "model": model,
        "temperature": 0.3,
    }
    if base_url:
        kwargs["base_url"] = base_url

    return ChatOpenAI(**kwargs)
