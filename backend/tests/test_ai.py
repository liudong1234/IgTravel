import pytest

from app.core.ai import create_chat_model
from app.core.config import Settings
from app.core.errors import AppConfigError


def test_create_chat_model_requires_supported_provider() -> None:
    config = Settings(ai_provider="unknown", ai_api_key="test-key", _env_file=None)

    with pytest.raises(AppConfigError, match="Unsupported AI_PROVIDER"):
        create_chat_model(config)


def test_create_chat_model_requires_api_key() -> None:
    config = Settings(ai_provider="deepseek", ai_api_key=None, _env_file=None)

    with pytest.raises(AppConfigError, match="AI_API_KEY is required"):
        create_chat_model(config)


def test_create_chat_model_uses_openai_compatible_config() -> None:
    config = Settings(
        ai_provider="deepseek",
        ai_api_key="sk-71485a4895124e7da94c19147d6547b7",
        ai_base_url="https://api.deepseek.com",
        ai_model="deepseek-v4-pro",
        _env_file=None,
    )

    model = create_chat_model(config)

    assert model.model_name == "deepseek-v4-pro"

